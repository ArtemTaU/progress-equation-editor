"""File-based stage transitions for one Editorial operator."""

from __future__ import annotations

from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from .charts.render import build_figure, render_chart
from .covers.compose import approved_cover_copy, compose_cover, cover_asset_metadata
from .export.markdown import render_article
from .validation import publication as checks
from .validation.contracts import publication_identity, validate_chart_specs, validate_input, validate_schema
from .validation.files import (
    EditorialError, canonical_hash, file_sha256, file_tree, hash_paths,
    read_json, read_text, read_yaml, write_bytes, write_yaml,
)
from .validation.images import inspect_bytes
from .validation.protection import committed_approved

STANDARDS = ("standards", "templates", "schemas", ".agents/skills", "assets", "references/approved_articles")
STAGE_ORDER = (
    "IMPORTED", "PLAN_DRAFT", "PLAN_APPROVED", "ASSETS_READY",
    "ARTICLE_DRAFT", "REVIEW_PASSED", "DISTRIBUTION_READY", "APPROVED",
)
MUTABLE_ARTICLE_FILES = {"article.md", "claim_map.json", "references.md"}


def _real_dir(root: Path, name: str, *, create=False) -> Path:
    folder = root / name
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise EditorialError(f"{name} must be a real repository directory")
    if create:
        folder.mkdir(exist_ok=True)
    return folder


def standard_hashes(root: Path) -> dict[str, str]:
    constitution = root / "AGENTS.md"
    if constitution.is_symlink() or not constitution.is_file():
        raise EditorialError("Protected AGENTS.md is missing")
    paths = {"AGENTS.md": constitution}
    for path in STANDARDS:
        folder = root / path
        if folder.is_dir():
            paths.update({f"{path}/{name}": item for name, item in file_tree(folder).items()
                          if item.name != ".gitkeep"})
    return dict(sorted((name, file_sha256(path)) for name, path in paths.items()))


def _generator(root: Path):
    result = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain"],
        capture_output=True, text=True, check=False,
    )
    version = "uncommitted"
    if result.returncode == 0 and not result.stdout.strip():
        result = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                                capture_output=True, text=True, check=False)
        if result.returncode == 0:
            version = result.stdout.strip()
    return {"agent": "Codex", "model": "unknown", "code_version": version}


@contextmanager
def locked_workspace(root: Path):
    work = _real_dir(root, "work", create=True)
    lock = work / "editorial.lock"
    if lock.is_symlink():
        raise EditorialError("Workspace lock cannot be a symlink")
    with lock.open("a+b") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def init_publication(root: Path, source_folder: Path, *, version: int = 1) -> dict:
    if version < 1:
        raise EditorialError("Publication version must be positive")
    research = validate_input(root, source_folder)
    identity = research.manifest
    expected_input = _real_dir(root, "input") / identity.id
    if source_folder.resolve() != expected_input.resolve():
        raise EditorialError("Install the approved package at input/<ID> through Research before import")
    name = identity.id if version == 1 else f"{identity.id}-v{version}"
    publications = _real_dir(root, "publications", create=True)
    destination = publications / name
    if destination.exists() or destination.is_symlink():
        raise EditorialError("Publication already exists. Import will not overwrite it")
    if committed_approved(root, name):
        raise EditorialError("Restore the existing approved edition before working on a new one")
    if version > 1:
        previous_name = identity.id if version == 2 else f"{identity.id}-v{version - 1}"
        previous = Publication(root, previous_name)
        if previous.manifest["status"] != "APPROVED":
            raise EditorialError("The previous edition must be approved before opening the next version")
        previous.verify_approved_snapshot()
    manifest = {
        **identity.model_dump(include={"id", "title", "type", "research_version", "research_ref"}),
        "publication_version": version,
        "input_hash": research.input_hash,
        "standard_hashes": standard_hashes(root),
        "status": "IMPORTED",
        "plan_hash": None,
        "reviewed_content_hash": None,
        "package_hash": None,
        "generator": _generator(root),
        "artifacts": [],
        "approvals": {"plan": None, "final": None},
    }
    validate_schema(root, "publication_package", manifest)
    with TemporaryDirectory(prefix="import-", dir=_real_dir(root, "work", create=True)) as temp:
        staging = Path(temp) / name
        staging.mkdir()
        write_yaml(staging / "manifest.yaml", manifest)
        staging.rename(destination)
    return manifest


class Publication:
    def __init__(self, root: Path, name: str):
        self.root = root
        self.name = name
        self.id, self.version = publication_identity(name)
        self.folder = _real_dir(_real_dir(root, "publications"), name)
        self.path = self.folder / "manifest.yaml"
        if self.path.is_symlink():
            raise EditorialError("Publication manifest cannot be a symlink")
        self.manifest = validate_schema(root, "publication_package", read_yaml(self.path))
        if (self.manifest["id"], self.manifest["publication_version"]) != (self.id, self.version):
            raise EditorialError("Publication ID/version does not match its directory")
        self.was_approved = self.manifest["status"] == "APPROVED" or committed_approved(root, name)

    @property
    def state_path(self) -> Path:
        return _real_dir(self.root, "work") / f"{self.name}-state.json"

    def _reason(self) -> dict:
        if self.state_path.is_file() and not self.state_path.is_symlink():
            return read_json(self.state_path)
        return {}

    def _save(self):
        if self.was_approved:
            raise EditorialError("Approved editions are immutable. Open a new version")
        validate_schema(self.root, "publication_package", self.manifest)
        write_yaml(self.path, self.manifest)

    def _set_status(self, status: str):
        self.manifest["status"] = status
        self._save()
        if status == "APPROVED":
            self.was_approved = True
        if self.state_path.is_file() and not self.state_path.is_symlink():
            self.state_path.unlink()

    def _reset(self, *, plan=False, assets=False, review=False, final=True):
        if plan:
            self.manifest["approvals"]["plan"] = None
            self.manifest["plan_hash"] = None
        if plan or assets:
            self.manifest["artifacts"] = []
        if plan or assets or review:
            self.manifest["reviewed_content_hash"] = None
        if final:
            self.manifest["approvals"]["final"] = None
            self.manifest["package_hash"] = None

    def _block(self, reason: str, *, kind="technical"):
        self.manifest["status"] = "BLOCKED"
        self._save()
        _real_dir(self.root, "work", create=True)
        write_bytes(self.state_path, json.dumps({"kind": kind, "reason": reason}).encode())

    def _assert_mutable(self):
        if self.was_approved:
            raise EditorialError("Approved editions are immutable. Open a new version")
        file_tree(self.folder)

    def _context(self):
        self._assert_mutable()
        if self.manifest["status"] == "BLOCKED" and self._reason().get("kind") == "input":
            raise EditorialError("Input must be reimported before resuming the draft")
        try:
            research = validate_input(self.root, _real_dir(self.root, "input") / self.id)
            if research.input_hash != self.manifest["input_hash"]:
                raise EditorialError("Research Package hash changed")
        except EditorialError as exc:
            self._reset(plan=True)
            reason = f"{exc}. Obtain approved input and reimport it"
            self._block(reason, kind="input")
            raise EditorialError(reason) from None
        if self.manifest["status"] == "BLOCKED" and self._reason().get("kind") == "research":
            raise EditorialError("Awaiting a corrected approved input from Research")
        current = standard_hashes(self.root)
        if current != self.manifest["standard_hashes"]:
            self._reset(plan=True)
            self.manifest["standard_hashes"] = current
            self._set_status("PLAN_DRAFT")
            raise EditorialError("Protected standards changed. Review and reapprove the plan")
        return research

    def reimport(self) -> dict:
        self._assert_mutable()
        research = validate_input(self.root, _real_dir(self.root, "input") / self.id)
        if self._reason().get("kind") == "research" and research.input_hash == self.manifest["input_hash"]:
            raise EditorialError("Research must supply a corrected approved input before reimport")
        self._reset(plan=True)
        self.manifest.update(research.manifest.model_dump(
            include={"title", "type", "research_version", "research_ref"}))
        self.manifest["input_hash"] = research.input_hash
        self.manifest["standard_hashes"] = standard_hashes(self.root)
        self._set_status("IMPORTED")
        return self.manifest

    def _plan(self, research):
        selected = {name: self.folder / name for name in ("article_plan.md", "chart_specs.json")}
        if not all(path.is_file() for path in selected.values()):
            if self.manifest["plan_hash"]:
                self._reset(plan=True)
                self._set_status("PLAN_DRAFT")
            raise EditorialError("The plan and chart specs are both required")
        plan = read_text(selected["article_plan.md"])
        digest = hash_paths(selected)[0]
        if self.manifest["plan_hash"] != digest:
            self._reset(plan=True)
            self._set_status("PLAN_DRAFT")
        try:
            cover = approved_cover_copy(plan, self.id)
            specs = validate_chart_specs(self.root, read_json(selected["chart_specs.json"]), research)
            cover_asset_metadata(cover, specs)
            illustrations = checks.planned_images(self.root, plan, specs)
        except EditorialError as exc:
            self._block(str(exc))
            raise
        return specs, cover, illustrations, digest

    def validate_plan(self):
        research = self._context()
        _, _, _, digest = self._plan(research)
        self.manifest["plan_hash"] = digest
        if checks.approval_matches(self.manifest, "plan", digest):
            if self.manifest["status"] in {"IMPORTED", "PLAN_DRAFT", "BLOCKED"}:
                self._set_status("PLAN_APPROVED")
            else:
                self._save()
        else:
            self.manifest["approvals"]["plan"] = None
            self._set_status("PLAN_DRAFT")
        return self.manifest

    def _approved_plan(self):
        research = self._context()
        specs, cover, illustrations, digest = self._plan(research)
        if self.manifest["plan_hash"] != digest or not checks.approval_matches(self.manifest, "plan", digest):
            self._reset(plan=True)
            self.manifest["plan_hash"] = digest
            self._set_status("PLAN_DRAFT")
            raise EditorialError("The current plan requires actual author approval")
        if self.manifest["status"] in {"PLAN_DRAFT", "IMPORTED"}:
            self._set_status("PLAN_APPROVED")
        return research, specs, cover, illustrations

    def _record_files(self, new_files: dict, *, replace_charts=False):
        retained = [
            item for item in self.manifest["artifacts"]
            if item["path"] not in new_files and not (replace_charts and item["path"].startswith("charts/"))
        ]
        for relative, image_metadata in new_files.items():
            path = self.folder / relative
            retained.append({"path": relative, "sha256": file_sha256(path),
                             "size_bytes": path.stat().st_size, **image_metadata})
        self.manifest["artifacts"] = sorted(retained, key=lambda item: item["path"])

    def _finish_assets(self, specs, cover, illustrations):
        self._reset(review=True)
        try:
            checks.verify_assets(file_tree(self.folder), specs, self.manifest, cover, illustrations)
        except EditorialError:
            self._set_status("PLAN_APPROVED")
        else:
            self._set_status("ASSETS_READY")
        return self.manifest

    def render_charts(self):
        research, specs, cover, illustrations = self._approved_plan()
        target = self.folder / "charts"
        if target.exists() and not target.is_dir():
            raise EditorialError("charts must be a directory")
        files = {}
        try:
            with TemporaryDirectory(prefix="charts-", dir=_real_dir(self.root, "work", create=True)) as directory:
                temp = Path(directory)
                staging = temp / "new"
                staging.mkdir()
                for spec in specs:
                    fig = build_figure(self.root, spec, research)
                    for suffix, payload in render_chart(fig, spec).items():
                        name = f"{spec['id']}.{suffix}"
                        info = inspect_bytes(payload, name)
                        files[f"charts/{name}"] = (
                            {"width": info.width, "height": info.height,
                             "alt_text": spec["alt_text"], "origin": "programmatic"} if info else {}
                        )
                        (staging / name).write_bytes(payload)
                _, current_specs, _, _ = self._approved_plan()
                if current_specs != specs:
                    raise EditorialError("Chart specs changed while rendering")
                if target.exists():
                    target.rename(temp / "previous")
                try:
                    if specs:
                        staging.rename(target)
                except OSError:
                    if (temp / "previous").exists():
                        (temp / "previous").rename(target)
                    raise
        except EditorialError as exc:
            if self.manifest["status"] not in {"BLOCKED", "PLAN_DRAFT"}:
                self._reset(review=True)
                self._block(str(exc))
            raise
        self._record_files(files, replace_charts=True)
        return self._finish_assets(specs, cover, illustrations)

    def compose_cover(
        self, artwork: Path, *, background_chart: Path | None = None, scene_artwork: Path | None = None,
        brand_header: Path | None = None,
    ):
        _, specs, copy, illustrations = self._approved_plan()
        if (self.folder / "cover.png").exists():
            raise EditorialError("Remove the draft cover.png before composing a replacement JPEG")
        try:
            metadata = cover_asset_metadata(copy, specs)
            content = compose_cover(self.root, self.manifest, copy, artwork,
                                    background_chart=background_chart, scene_artwork=scene_artwork,
                                    brand_header=brand_header)
            info = inspect_bytes(content, "cover.jpg")
            _, _, current_copy, _ = self._approved_plan()
            if current_copy != copy:
                raise EditorialError("Cover copy changed while composing")
        except EditorialError as exc:
            if self.manifest["status"] not in {"BLOCKED", "PLAN_DRAFT"}:
                self._reset(review=True)
                self._block(str(exc))
            raise
        write_bytes(self.folder / "cover.jpg", content)
        self._record_files({"cover.jpg": {"width": info.width, "height": info.height, **metadata}})
        return self._finish_assets(specs, copy, illustrations)

    def _article_inputs(self):
        research, specs, cover, illustrations = self._approved_plan()
        tree = file_tree(self.folder)
        try:
            images = checks.verify_assets(tree, specs, self.manifest, cover, illustrations)
        except EditorialError as exc:
            self._reset(review=True)
            self._block(str(exc))
            raise
        return research, specs, cover, tree, images

    def export_html(self):
        research, specs, cover, tree, images = self._article_inputs()
        if not MUTABLE_ARTICLE_FILES <= tree.keys():
            raise EditorialError("Complete article.md, claim_map.json and references.md before export")
        content, _ = render_article(self.folder, image_titles=checks.image_titles(images))
        old = tree.get("article.html")
        if old is None or old.read_bytes() != content:
            write_bytes(self.folder / "article.html", content)
            self._reset(review=True)
            self._set_status("ARTICLE_DRAFT")
        tree = file_tree(self.folder)
        digest = checks.verify_article(self.root, self.folder, tree, specs, research, cover, images)
        if self.manifest["reviewed_content_hash"] != digest:
            self._reset(review=True)
            self._set_status("ARTICLE_DRAFT")
        return digest

    def _review(self):
        research, specs, cover, tree, images = self._article_inputs()
        if not checks.REVIEW_FILES <= tree.keys():
            raise EditorialError("Complete article files before review")
        try:
            digest = checks.verify_article(self.root, self.folder, tree, specs, research, cover, images)
            if "quality_report.json" not in tree:
                raise EditorialError("quality_report.json is required")
            report = checks.read_review(self.root, tree, digest)
            if report["status"] == "PASS":
                checks.assert_publishable_sources(research)
        except EditorialError:
            self._reset(review=True)
            self._set_status("ARTICLE_DRAFT")
            raise
        return report, tree, specs, images

    def record_review(self):
        report, tree, _, _ = self._review()
        if self.manifest["reviewed_content_hash"] != report["reviewed_content_hash"]:
            self._reset(review=True)
        if report["status"] == "PASS":
            self.manifest["reviewed_content_hash"] = report["reviewed_content_hash"]
            if self.manifest["status"] != "DISTRIBUTION_READY":
                self._set_status("REVIEW_PASSED")
        elif report["status"] == "REVISION_REQUIRED":
            self._reset(review=True)
            self._set_status("ARTICLE_DRAFT")
        else:
            self._reset(review=True)
            reason = "Reviewer rejected Research evidence. A Research request is required"
            if "research_requests.md" in tree and read_text(tree["research_requests.md"]).strip():
                reason = "Reviewer rejected Research evidence. See research_requests.md"
            self._block(reason, kind="research")
        return self.manifest

    def block_after_revisions(self):
        report, _, _, _ = self._review()
        if report["status"] != "REVISION_REQUIRED":
            raise EditorialError("Revision limit applies to unresolved Editorial review issues")
        self._reset(review=True)
        self._block("Three revision iterations completed. See unresolved issues in quality_report.json")
        return self.manifest

    def validate_publication(self):
        if self.was_approved:
            self.verify_approved_snapshot()
            return self.manifest
        report, tree, specs, images = self._review()
        if report["status"] != "PASS":
            self.record_review()
            raise EditorialError("Current content needs a PASS review before final validation")
        if self.manifest["reviewed_content_hash"] != report["reviewed_content_hash"]:
            self._reset(review=True)
            self._set_status("ARTICLE_DRAFT")
            raise EditorialError("Record the current PASS using record-review before validating distribution")
        try:
            if not checks.BASE_FILES <= tree.keys():
                raise EditorialError("Complete the distribution files before final validation")
            checks.verify_distribution(self.root, tree)
            digest, artifacts = checks.inventory_package(tree, specs, images)
        except EditorialError:
            self._reset()
            self._set_status("REVIEW_PASSED")
            raise
        if self.manifest["package_hash"] != digest:
            self.manifest["approvals"]["final"] = None
        self.manifest["package_hash"] = digest
        self.manifest["artifacts"] = artifacts
        self._set_status("DISTRIBUTION_READY")
        return self.manifest

    def finalize(self):
        self._assert_mutable()
        self.validate_publication()
        if not checks.approval_matches(self.manifest, "final", self.manifest["package_hash"]):
            self.manifest["approvals"]["final"] = None
            self._save()
            raise EditorialError("Current package requires a separate actual author approval")
        self._set_status("APPROVED")
        return self.manifest

    def verify_approved_snapshot(self):
        tree = file_tree(self.folder)
        if self.manifest["status"] != "APPROVED":
            raise EditorialError("Approved edition manifest cannot be downgraded")
        if not checks.BASE_FILES <= tree.keys():
            raise EditorialError("Approved edition is missing required artifacts")
        digest, hashes = hash_paths({name: path for name, path in tree.items() if name != "manifest.yaml"})
        artifacts = self.manifest["artifacts"]
        recorded = {artifact["path"]: artifact["sha256"] for artifact in artifacts}
        plan = canonical_hash({name: hashes[name] for name in ("article_plan.md", "chart_specs.json")})
        if (
            digest != self.manifest["package_hash"] or recorded != hashes or len(artifacts) != len(hashes)
            or plan != self.manifest["plan_hash"]
            or not checks.approval_matches(self.manifest, "final", digest)
            or not checks.approval_matches(self.manifest, "plan", plan)
        ):
            raise EditorialError("Approved edition differs from its stored package or approvals")
        specs = validate_schema(self.root, "chart_spec", read_json(tree["chart_specs.json"]))
        reviewed = checks.article_content_hash(tree, specs)
        if (reviewed != self.manifest["reviewed_content_hash"]
                or checks.read_review(self.root, tree, reviewed)["status"] != "PASS"):
            raise EditorialError("Approved edition lacks current PASS review")
        for artifact in artifacts:
            name = artifact["path"]
            if tree[name].stat().st_size != artifact["size_bytes"]:
                raise EditorialError("Approved artifact size is inconsistent")
            inspect_bytes(tree[name].read_bytes(), name)

    def status(self):
        if self.was_approved:
            self.verify_approved_snapshot()
        elif self.manifest["status"] != "BLOCKED":
            try:
                research = self._context()
                if self.manifest["plan_hash"]:
                    specs, cover, illustrations, digest = self._plan(research)
                    phase = self.manifest["status"]
                    if phase in STAGE_ORDER[2:] and not checks.approval_matches(self.manifest, "plan", digest):
                        self._reset(plan=True)
                        self.manifest["plan_hash"] = digest
                        self._set_status("PLAN_DRAFT")
                    elif phase in STAGE_ORDER[3:]:
                        self._refresh_produced_status(specs, cover, illustrations)
            except EditorialError as exc:
                if self.manifest["status"] not in {"BLOCKED", "PLAN_DRAFT"}:
                    self._reset(review=True)
                    self._block(str(exc))
        return {
            "id": self.id, "publication_version": self.version, "status": self.manifest["status"],
            "reason": self._reason().get("reason") if self.manifest["status"] == "BLOCKED" else None,
            "input_hash": self.manifest["input_hash"],
            "standards_hash": canonical_hash(self.manifest["standard_hashes"]),
            **{name: self.manifest[name] for name in ("plan_hash", "reviewed_content_hash", "package_hash")},
        }

    def _refresh_produced_status(self, specs, cover, illustrations):
        tree = file_tree(self.folder)
        try:
            checks.verify_assets(tree, specs, self.manifest, cover, illustrations)
        except EditorialError:
            self._reset(review=True)
            self._set_status("PLAN_APPROVED")
            return
        if self.manifest["reviewed_content_hash"]:
            try:
                digest = checks.article_content_hash(tree, specs)
                report = checks.read_review(self.root, tree, digest) if "quality_report.json" in tree else {}
                if digest != self.manifest["reviewed_content_hash"] or report.get("status") != "PASS":
                    raise EditorialError("The recorded review is stale")
            except EditorialError:
                self._reset(review=True)
                self._set_status("ARTICLE_DRAFT")
                return
        if self.manifest["package_hash"]:
            current, _ = hash_paths({name: path for name, path in tree.items() if name != "manifest.yaml"})
            if current != self.manifest["package_hash"]:
                self._reset()
                self._set_status("REVIEW_PASSED")
