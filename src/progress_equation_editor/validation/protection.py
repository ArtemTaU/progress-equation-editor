"""Protected controls for Git paths, historical image blobs and approved editions."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess

import yaml

from .files import EditorialError, UniqueKeyLoader
from .images import inspect_bytes, inspect_file

PACKAGE = "src/progress_equation_editor"
PROTECTED_ROOTS = {
    ".agents/skills", ".github", "assets", "references/approved_articles",
    "schemas", "standards", "templates", f"{PACKAGE}/validation",
}
PROTECTED_FILES = {
    ".gitignore", ".python-version", "AGENTS.md", "pyproject.toml", "uv.lock",
    f"{PACKAGE}/__init__.py", f"{PACKAGE}/cli.py", f"{PACKAGE}/pipeline.py",
    "tests/test_image_limits.py", "tests/test_protection.py",
}
SAFE_REVISION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")
MANIFEST_PATH = re.compile(r"(publications/[LRGPI][0-9]{3}(?:-v[0-9]+)?)/manifest\.yaml$")
REGULAR_MODES = {b"100644", b"100755"}


def _git(root: Path, *args: str, allow_missing=False) -> bytes | None:
    result = subprocess.run(
        ["git", "-C", str(root), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False
    )
    if result.returncode != 0:
        if allow_missing:
            return None
        raise EditorialError(f"Git inspection failed for {args[0]}")
    return result.stdout


def _commit(root: Path, revision: str) -> str:
    if not SAFE_REVISION.fullmatch(revision):
        raise EditorialError("Expected a Git commit SHA or simple ref")
    return _git(root, "rev-parse", "--verify", f"{revision}^{{commit}}").decode().strip()


def _names(raw: bytes) -> list[str]:
    return [os.fsdecode(name) for name in raw.split(b"\x00") if name]


def _blob_mode(root, revision):
    for item in _git(root, "ls-tree", "-r", "-z", revision).split(b"\x00"):
        if item:
            metadata, path = item.split(b"\t", 1)
            mode, kind, oid = metadata.split()
            yield os.fsdecode(path), mode, kind, oid.decode()


def _index(root):
    for item in _git(root, "ls-files", "--stage", "-z").split(b"\x00"):
        if item:
            metadata, path = item.split(b"\t", 1)
            mode, oid, stage = metadata.split()
            if stage != b"0":
                raise EditorialError("Resolve index conflicts before validation")
            yield os.fsdecode(path), mode, oid.decode()


def protected_path(path: str) -> bool:
    return path in PROTECTED_FILES or any(path == prefix or path.startswith(prefix + "/") for prefix in PROTECTED_ROOTS)


def _approved_manifest(raw: bytes, path: str) -> bool:
    try:
        manifest = yaml.load(raw, Loader=UniqueKeyLoader)
    except (yaml.YAMLError, EditorialError, RecursionError, UnicodeError):
        raise EditorialError(f"{path}: cannot safely classify the base publication manifest") from None
    if not isinstance(manifest, dict) or not isinstance(manifest.get("status"), str):
        raise EditorialError(f"{path}: cannot classify the base publication manifest")
    return manifest["status"] == "APPROVED"


def committed_approved(root, publication_name: str) -> bool:
    path = f"publications/{publication_name}/manifest.yaml"
    for revision in ("HEAD:", ":"):
        content = _git(root, "show", f"{revision}{path}", allow_missing=True)
        if content is not None and _approved_manifest(content, path):
            return True
    return False


def _approved_directories(root, baseline):
    result = set()
    for path, mode, kind, oid in _blob_mode(root, baseline):
        match = MANIFEST_PATH.fullmatch(path)
        if match:
            if kind != b"blob" or mode not in REGULAR_MODES:
                raise EditorialError(f"{path}: expected a plain Git manifest")
            if _approved_manifest(_git(root, "cat-file", "blob", oid), path):
                result.add(match[1])
    return result


def _under(path, prefixes):
    return any(path == prefix or path.startswith(prefix + "/") for prefix in prefixes)


def _history(root, base, head):
    commits = _git(root, "rev-list", "--reverse", f"{base}..{head}").decode().splitlines()
    for commit in commits:
        changed_paths = _names(_git(root, "diff-tree", "--root", "-m", "-r", "-z",
                                    "--no-commit-id", "--name-only", "--no-renames", commit))
        yield commit, set(changed_paths)


def validate_git_images(root: Path, *, base=None, head="HEAD") -> dict:
    checked = set()
    images, staged, history = 0, 0, 0

    def inspect_blob(path, mode, oid):
        nonlocal images
        if mode not in REGULAR_MODES:
            raise EditorialError(f"{path}: symlinks and submodules cannot bypass Git image checks")
        key = (oid, Path(path).suffix.lower())
        if key not in checked:
            info = inspect_bytes(_git(root, "cat-file", "blob", oid), path)
            images += int(info is not None)
            checked.add(key)

    if base is not None:
        baseline, tip = _commit(root, base), _commit(root, head)
        for commit, changes in _history(root, baseline, tip):
            history += 1
            for path, mode, kind, oid in _blob_mode(root, commit):
                if path in changes:
                    inspect_blob(path, mode, oid)
        for path, mode, kind, oid in _blob_mode(root, tip):
            inspect_blob(path, mode, oid)
    else:
        baseline = _git(root, "rev-parse", "--verify", "HEAD", allow_missing=True)
        if baseline:
            for path, mode, kind, oid in _blob_mode(root, baseline.decode().strip()):
                inspect_blob(path, mode, oid)
        for path, mode, oid in _index(root):
            staged += 1
            inspect_blob(path, mode, oid)
            working = root / path
            if working.is_symlink() or any(parent.is_symlink() for parent in working.parents
                                           if parent != root and parent.is_relative_to(root)):
                raise EditorialError(f"{path}: symlink in tracked working tree")
            if working.exists():
                inspect_file(working, path)

        # Draft publication and initial reference images can be checked before staging.
        for path in _names(_git(root, "ls-files", "-z", "--others", "--exclude-standard")):
            inspect_file(root / path, path)
    return {"image_blobs": images, "index_entries": staged, "proposed_commits": history}


def validate_protection(root: Path, *, base=None, head="HEAD", review_protected=False) -> dict:
    """Reject protected local mutations. In CI list protected proposals for enforced owner review."""
    if base is None:
        baseline = _commit(root, "HEAD")
        # --no-renames exposes both sides and handles changes copied out of a protected path.
        changed = _names(_git(root, "diff", "--cached", "--name-only", "-z", "--no-renames", baseline))
        current = _approved_directories(root, baseline)
    else:
        baseline, tip = _commit(root, base), _commit(root, head)
        # Compare baseline and check historical additions that vanish before the PR tip.
        changed = _names(_git(root, "diff", "--name-only", "-z", "--no-renames", baseline, tip))
        current = _approved_directories(root, baseline)
        for commit, paths in _history(root, baseline, tip):
            if any(_under(path, current) for path in paths):
                raise EditorialError("A proposed commit changes files within an approved edition")
            current |= _approved_directories(root, commit)
            changed.extend(paths)
    if any(_under(path, {"input"}) for path in changed):
        raise EditorialError("Research input is read-only and private")
    if base is None and any(_under(path, current) for path in changed):
        raise EditorialError("Approved edition is immutable, including additions, renames and deletions")
    if base is not None:
        baseline_approved = _approved_directories(root, baseline)
        if any(_under(path, baseline_approved) for path in changed):
            raise EditorialError("An approved base edition was changed")
    protected = sorted({path for path in changed if protected_path(path)})
    if protected and not (base is not None and review_protected):
        raise EditorialError("Author-protected changes require author review: " + ", ".join(protected))
    return {"protected_paths_requiring_owner_review": protected, "approved_editions_checked": len(current)}


def main():
    """Standalone, base-trusted PR policy. The candidate code is tested elsewhere."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args()
    try:
        policy = validate_protection(args.repository, base=args.base, head=args.head,
                                     review_protected=args.base is not None)
        images = validate_git_images(args.repository, base=args.base, head=args.head)
    except (EditorialError, OSError) as exc:
        print(f"Editorial protection: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({**policy, **images}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
