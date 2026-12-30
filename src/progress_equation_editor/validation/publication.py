"""Validate publication files without issuing author approvals."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import re
from urllib.parse import urlsplit

from markdown_it import MarkdownIt

from ..covers.compose import cover_asset_metadata
from ..export.markdown import MARKDOWN, render_article
from .contracts import validate_schema, unique_by
from .files import EditorialError, canonical_hash, hash_paths, parse_json, read_json, read_text, relative_parts
from .images import inspect_file

REVIEW_FILES = {"article.md", "article.html", "claim_map.json", "references.md", "chart_specs.json"}
BASE_FILES = REVIEW_FILES | {
    "manifest.yaml", "article_plan.md", "quality_report.json", "linkedin_post.md",
    "seo_metadata.json", "hashtags.txt", "suggested_mentions.json",
}
COVER_NAMES = {"cover.jpg", "cover.png"}
IMAGE_EXTENSIONS = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}
APPROVAL_FIELDS = ("content_hash", "input_hash", "standards_hash")


def approval_matches(manifest: dict, stage: str, content_hash: str | None) -> bool:
    record = manifest["approvals"][stage]
    if not record or content_hash is None:
        return False
    try:
        approved_at = datetime.fromisoformat(record["approved_at"])
    except ValueError:
        return False
    if approved_at.utcoffset() != timedelta(0):
        return False
    expected = content_hash, manifest["input_hash"], canonical_hash(manifest["standard_hashes"])
    return all(record[field] == value for field, value in zip(APPROVAL_FIELDS, expected))


def chart_paths(specs: list[dict]) -> set[str]:
    return {f"charts/{spec['id']}.{suffix}" for spec in specs for suffix in ("png", "svg", "html")}


def planned_images(root: Path, plan: str, charts: list[dict]) -> dict[str, str]:
    blocks = [token.content for token in MARKDOWN.parse(plan)
              if token.type == "fence" and token.level == 0 and token.info.strip() == "images"]
    if not blocks:
        return {}
    if len(blocks) != 1:
        raise EditorialError("The plan may contain one fenced images block")
    specs = validate_schema(root, "image_spec", parse_json(blocks[0]))
    images = {
        f"fig_{int(number):02d}": spec["title"].strip()
        for number, spec in unique_by(specs, "number", "image specifications").items()
    }
    if images.keys() & {spec["id"] for spec in charts}:
        raise EditorialError("Charts and images must use distinct figure numbers")
    return images


def image_paths(tree: dict) -> set[str]:
    return {name for name in tree if name.startswith("images/")}


def image_titles(metadata: dict) -> dict[str, str]:
    return {name: metadata[name]["alt_text"] for name in image_paths(metadata)}


def cover_path(tree: dict[str, Path]) -> str:
    present = COVER_NAMES & tree.keys()
    if len(present) != 1:
        raise EditorialError("Exactly one final cover.jpg or cover.png is required")
    return next(iter(present))


def article_content_hash(tree: dict[str, Path], specs: list[dict]) -> str:
    needed = REVIEW_FILES | chart_paths(specs) | image_paths(tree) | {cover_path(tree)}
    if not needed <= tree.keys():
        raise EditorialError("Reviewer inputs or figure exports are incomplete")
    return hash_paths({name: tree[name] for name in needed})[0]


def _verify_editorial_images(tree: dict[str, Path], planned: dict[str, str]) -> dict:
    images = {}
    seen = set()
    for name in sorted(image_paths(tree)):
        path = Path(name)
        if path.parent != Path("images") or path.suffix.lower() not in IMAGE_EXTENSIONS:
            raise EditorialError(f"{name}: expected an image file directly in images/")
        if path.stem not in planned:
            raise EditorialError(f"{name}: image number is missing from the approved plan")
        if path.stem in seen:
            raise EditorialError(f"{name}: only one image file may use a figure number")
        info = inspect_file(tree[name], name)
        if info is None:
            raise EditorialError(f"{name}: expected image contents")
        size = {field: value for field in ("width", "height") if (value := getattr(info, field))}
        images[name] = {"origin": "editorial", "alt_text": planned[path.stem], **size}
        seen.add(path.stem)
    if missing := planned.keys() - seen:
        raise EditorialError(f"Add the planned images to images/: {', '.join(sorted(missing))}")
    return images


def verify_assets(tree, specs, manifest, cover_copy, planned):
    cover = cover_path(tree)
    expected_charts = chart_paths(specs)
    actual_charts = {name for name in tree if name.startswith("charts/")}
    if expected_charts != actual_charts:
        raise EditorialError("Chart exports do not match the approved specifications")
    if (cover_copy["origin"] == "ai_generated") != ("cover_prompt.md" in tree):
        raise EditorialError("A cover prompt is required only when generation was used")
    if "cover_prompt.md" in tree and not read_text(tree["cover_prompt.md"]).strip():
        raise EditorialError("Record the actual cover prompt or explicitly document unavailable prompt details")
    artifacts = unique_by(manifest["artifacts"], "path", "manifest artifacts")
    images = {}
    _, hashes = hash_paths({name: tree[name] for name in expected_charts | {cover}})
    for name in expected_charts | {cover}:
        if name not in artifacts or artifacts[name]["sha256"] != hashes[name]:
            raise EditorialError(f"{name}: current bytes differ from the recorded programmatic output")
        if artifacts[name]["size_bytes"] != tree[name].stat().st_size:
            raise EditorialError(f"{name}: stale artifact size")
    info = inspect_file(tree[cover], cover)
    if (
        info is None or info.format not in {"JPEG", "PNG"}
        or info.width * 9 != info.height * 16 or not 1280 <= info.width <= 1920
    ):
        raise EditorialError("Cover must decode at an allowed 16:9 size")
    if cover_copy["layout"] == "reference" and (
        info.format != "JPEG" or info.width < 1536 or tree[cover].stat().st_size >= 1_000_000
    ):
        raise EditorialError("Reference covers must be JPEG at 1536 × 864 or higher and under 1 MB")
    images[cover] = cover_asset_metadata(cover_copy, specs)
    for spec in specs:
        for extension in ("png", "svg"):
            images[f"charts/{spec['id']}.{extension}"] = {
                "origin": "programmatic", "alt_text": spec["alt_text"],
            }
    for name, metadata in images.items():
        info = inspect_file(tree[name], name)
        expected = "PNG" if name.endswith(".png") else "SVG" if name.endswith(".svg") else "JPEG"
        if info is None or info.format != expected:
            raise EditorialError(f"{name}: invalid output format")
        if name != cover and (
            (info.width, info.height) not in {(1200, 800), (1800, 1200)}
        ):
            raise EditorialError(f"{name}: invalid chart canvas")
        metadata.update(width=info.width, height=info.height)
        if any(artifacts[name].get(field) != value for field, value in metadata.items()):
            raise EditorialError(f"{name}: artifact metadata does not match approved output")
    return {**images, **_verify_editorial_images(tree, planned)}


def verify_article(root, folder, tree, specs, research, cover_copy, image_metadata) -> str:
    titles = image_titles(image_metadata)
    expected_html, links = render_article(folder, image_titles=titles)
    if tree["article.html"].read_bytes() != expected_html:
        raise EditorialError("article.html was not generated from the current article.md")
    images = {f"charts/{spec['id']}.png": spec["alt_text"] for spec in specs}
    images[cover_path(tree)] = cover_copy["alt_text"]
    seen = set()
    for link in links:
        if link.path in titles:
            caption = re.fullmatch(r"(?i:fig(?:ure)?\.?)[ \t]+0*([1-9][0-9]*)\.[ \t]+(.+)", link.caption)
            expected_number = Path(link.path).stem[4:].lstrip("0")
            if not caption or caption.groups() != (expected_number, titles[link.path]):
                raise EditorialError(f"{link.path}: add its approved figure number and title immediately after the image")
            if link.path in seen:
                raise EditorialError(f"{link.path}: place the planned image once in the article")
            image_metadata[link.path]["alt_text"] = link.alt
            seen.add(link.path)
        elif images.get(link.path) != link.alt:
            raise EditorialError("Article image or alt text differs from the approved asset")
    if missing := titles.keys() - seen:
        raise EditorialError(f"Place the planned images in the article: {', '.join(sorted(missing))}")
    article = read_text(tree["article.md"])
    for spec in specs:
        image_path = f"charts/{spec['id']}.png"
        number = re.compile(rf"\b(?:fig(?:ure)?\.?)[ \t]+{spec['id'][4:]}\b", re.IGNORECASE)
        if not any(link.path == image_path for link in links) or not number.search(article):
            raise EditorialError(f"{spec['id']}: missing matching chart and figure number in the article")
        if spec["caption"] not in article:
            raise EditorialError(f"{spec['id']}: approved caption is missing")

    claims = validate_schema(root, "claim_map", read_json(tree["claim_map.json"]))
    unique_by(claims, "id", "claim map")
    references = read_text(tree["references.md"])
    used_sources = {source for spec in specs for source in spec["source_ids"]}
    for claim in claims:
        if claim["quote"] not in article:
            raise EditorialError("A claim map quote does not match the article")
        finding_ids, source_ids = set(claim["finding_ids"]), set(claim["source_ids"])
        if not finding_ids <= research.findings.keys() or not source_ids <= research.sources.keys():
            raise EditorialError("A claim map link references unknown evidence")
        if finding_ids:
            supporting_sets = [set(research.findings[key].sources) for key in finding_ids]
            allowed = set().union(*supporting_sets)
            if not source_ids <= allowed or any(not source_ids & supporting for supporting in supporting_sets):
                raise EditorialError("Claim map sources do not support all linked findings")
        used_sources.update(source_ids)
    for key in used_sources:
        source = research.sources[key]
        if source.url not in references or source.citation not in references:
            raise EditorialError(f"{key}: bibliography must include the approved citation and URL")
        if source.locator is not None and source.locator not in references:
            raise EditorialError(f"{key}: bibliography omits the approved locator")
    return article_content_hash(tree, specs)


def read_review(root, tree, actual_hash):
    report = validate_schema(root, "quality_report", read_json(tree["quality_report.json"]))
    unique_by(report["checks"], "gate", "quality report gates")
    unique_by(report["issues"], "id", "quality report issues")
    if report["reviewed_content_hash"] != actual_hash:
        raise EditorialError("Quality report does not cover the current article and assets")
    return report


def assert_publishable_sources(research) -> None:
    for source in research.sources.values():
        domain = urlsplit(source.url).hostname.lower().rstrip(".")
        if domain in {"example.com", "example.org", "example.net", "localhost"} or domain.endswith((".example", ".invalid", ".test")):
            raise EditorialError("Synthetic or placeholder sources cannot pass production source review")


def verify_distribution(root, tree):
    seo = validate_schema(root, "seo_metadata", read_json(tree["seo_metadata.json"]))
    token_list = MarkdownIt().parse(read_text(tree["article.md"]))
    first_title = next(
        (token_list[index + 1].content for index, token in enumerate(token_list)
         if token.type == "heading_open" and token.tag == "h1"),
        "",
    )
    if seo["article_title"] != first_title:
        raise EditorialError("SEO article_title must match the article heading")
    if seo["article_title"] in seo["alternative_titles"]:
        raise EditorialError("Alternative titles must differ from the primary title")
    announcement = read_text(tree["linkedin_post.md"])
    if not announcement.strip() or seo["discussion_question"] not in announcement:
        raise EditorialError("The announcement must contain its professional discussion question")
    hashtags = read_text(tree["hashtags.txt"]).splitlines()
    if (
        not 3 <= len(hashtags) <= 5 or "#TheProgressEquation" not in hashtags
        or len(set(tag.casefold() for tag in hashtags)) != len(hashtags)
        or any(not re.fullmatch(r"#[\w]+", tag) for tag in hashtags)
    ):
        raise EditorialError("Use 3–5 unique hashtags including #TheProgressEquation, one per line")
    mentions = validate_schema(root, "suggested_mentions", read_json(tree["suggested_mentions.json"]))
    unique_by(mentions, "profile_url", "suggested_mentions.json")
    if any(item.get("approved", False) and item["verification_status"] != "verified" for item in mentions):
        raise EditorialError("Unverified mentions cannot be marked approved")


def inventory_package(tree, specs, image_metadata):
    required = BASE_FILES | chart_paths(specs) | image_paths(image_metadata) | {cover_path(tree)}
    optional = {"research_requests.md", "cover_prompt.md"}
    if not required <= tree.keys() <= required | optional:
        raise EditorialError("Publication files are missing or outside the V1 package contract")
    released = {name: path for name, path in tree.items() if name != "manifest.yaml"}
    package_hash, hashes = hash_paths(released)
    artifacts = []
    for name, path in sorted(released.items()):
        relative_parts(name)
        info = inspect_file(path, name)
        if bool(info) != (name in image_metadata):
            raise EditorialError("Every image must have approved provenance and alt text")
        artifacts.append({"path": name, "sha256": hashes[name], "size_bytes": path.stat().st_size,
                          **image_metadata.get(name, {})})
    return package_hash, artifacts
