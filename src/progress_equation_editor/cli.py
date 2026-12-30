"""The local V1 command-line interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

from .pipeline import Publication, init_publication, locked_workspace
from .validation.contracts import validate_input
from .validation.files import EditorialError, canonical_hash
from .validation.protection import validate_git_images, validate_protection


def repository_root() -> Path:
    result = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if result.returncode:
        raise EditorialError("Run progress-editor inside the Editorial Git repository")
    root = Path(result.stdout.strip())
    if not (root / "schemas" / "research_package.json").is_file():
        raise EditorialError("Editorial standards are missing from the repository root")
    return root


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(prog="progress-editor")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("validate-input").add_argument("path", type=Path)
    init = commands.add_parser("init-publication")
    init.add_argument("path", type=Path)
    init.add_argument("--version", type=int, default=1)
    for name in (
        "status", "validate-plan", "render-charts", "export-html", "record-review",
        "validate-publication", "finalize-publication", "reimport-publication", "block-after-revisions",
    ):
        commands.add_parser(name).add_argument("id")
    cover = commands.add_parser("compose-cover")
    cover.add_argument("id")
    cover.add_argument("--artwork", required=True, type=Path)
    cover.add_argument("--background-chart", type=Path)
    cover.add_argument("--scene-artwork", type=Path)
    cover.add_argument("--brand-header", type=Path)
    images = commands.add_parser("validate-images")
    images.add_argument("--base")
    images.add_argument("--head", default="HEAD")
    protection = commands.add_parser("validate-protection")
    protection.add_argument("--base")
    protection.add_argument("--head", default="HEAD")
    return cli


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        root = repository_root()
        if args.command == "validate-input":
            research = validate_input(root, args.path.absolute())
            output = {"id": research.manifest.id, "input_hash": research.input_hash}
        elif args.command == "validate-images":
            output = validate_git_images(root, base=args.base, head=args.head)
        elif args.command == "validate-protection":
            output = validate_protection(root, base=args.base, head=args.head)
        else:
            with locked_workspace(root):
                if args.command == "init-publication":
                    output = init_publication(root, args.path.absolute(), version=args.version)
                else:
                    publication = Publication(root, args.id)
                    method = {
                        "status": publication.status,
                        "validate-plan": publication.validate_plan,
                        "render-charts": publication.render_charts,
                        "compose-cover": lambda: publication.compose_cover(
                            args.artwork.absolute(),
                            background_chart=(args.background_chart.absolute() if args.background_chart else None),
                            scene_artwork=(args.scene_artwork.absolute() if args.scene_artwork else None),
                            brand_header=(args.brand_header.absolute() if args.brand_header else None),
                        ),
                        "export-html": publication.export_html,
                        "record-review": publication.record_review,
                        "validate-publication": publication.validate_publication,
                        "finalize-publication": publication.finalize,
                        "reimport-publication": publication.reimport,
                        "block-after-revisions": publication.block_after_revisions,
                    }[args.command]
                    output = method()
                if isinstance(output, dict) and "standard_hashes" in output:
                    fields = ("id", "publication_version", "status", "input_hash",
                              "plan_hash", "reviewed_content_hash", "package_hash")
                    output = {**{field: output[field] for field in fields},
                              "standards_hash": canonical_hash(output["standard_hashes"])}
                elif isinstance(output, str):
                    output = {"reviewed_content_hash": output}
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (EditorialError, OSError, UnicodeError) as exc:
        print(f"progress-editor: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
