"""End-to-end V1 rehearsal. All approvals and source assertions here are synthetic."""

from __future__ import annotations

import json
import re

from PIL import Image
import pytest

from conftest import (
    GATES, NOTICE, chart_fixture, dump, git, open_draft, write_approval, write_plan, write_review,
)
from progress_equation_editor.charts.data import histogram, series
from progress_equation_editor.charts.render import build_figure
from progress_equation_editor.cli import main
from progress_equation_editor.covers.compose import approved_cover_copy
from progress_equation_editor.pipeline import Publication, init_publication
from progress_equation_editor.validation.contracts import validate_input
from progress_equation_editor.validation.files import EditorialError, file_sha256, file_tree, hash_paths, read_json
from progress_equation_editor.validation.images import MAX_IMAGE_BYTES, inspect_file
from progress_equation_editor.validation import publication as checks

HEADLINE = NOTICE
CLAIM = "The test series starts at 100 in 2015 and ends at 11 in 2025."
QUESTION = "Which validation check would you add to this synthetic demonstration?"


def make_article(draft, specs):
    lines = [
        f"# {HEADLINE}", "",
        "Can the editorial workflow preserve values through its exports?", "",
        f"{CLAIM} The values come from the [synthetic test source](https://example.com/).",
        "They illustrate the workflow and have no historical interpretation.", "",
    ]
    for spec in specs:
        lines.extend((
            f"![{spec['alt_text']}](charts/{spec['id']}.png)",
            f"FIG. {spec['id'][4:]}. {spec['caption']}",
            f"[Interactive figure](charts/{spec['id']}.html)", "",
        ))
    lines.extend(["## References", "", "[Synthetic data — design reference only](references.md)", ""])
    (draft.folder / "article.md").write_text("\n".join(lines), encoding="utf-8")
    (draft.folder / "references.md").write_text(
        "# References\n\n"
        "- [Synthetic data — design reference only](https://example.com/), V1 test fixture\n",
        encoding="utf-8",
    )
    dump(draft.folder / "claim_map.json", [
        {"id": "C01", "quote": CLAIM, "finding_ids": ["F01"], "source_ids": ["S01"]},
    ])


def make_distribution(folder):
    (folder / "linkedin_post.md").write_text(f"# {HEADLINE}\n\nSynthetic output for QA.\n\n{QUESTION}\n")
    (folder / "hashtags.txt").write_text("#TheProgressEquation\n#Research\n#DataAnalytics\n")
    dump(folder / "seo_metadata.json", {
        "article_title": HEADLINE,
        "alternative_titles": ["An Editorial Workflow Rehearsal", "Testing Editorial Data Lineage"],
        "seo_title": "Synthetic Editorial Demonstration",
        "seo_description": "A test of file validation, visualization and approval stages.",
        "discussion_question": QUESTION,
    })
    dump(folder / "suggested_mentions.json", [])


def _draft_with_no_figures(repo, artwork):
    draft = open_draft(repo)
    write_plan(draft)
    draft.validate_plan()
    write_approval(draft, "plan")
    assert draft.validate_plan()["status"] == "PLAN_APPROVED"
    assert draft.render_charts()["status"] == "PLAN_APPROVED"
    assert draft.compose_cover(artwork)["status"] == "ASSETS_READY"
    make_article(draft, [])
    digest = draft.export_html()
    return draft, digest


def test_t08_approved_data_and_theme(repo):
    research = validate_input(repo, repo / "input" / "L001")
    line, bar, hist = chart_fixture()
    line_figure = build_figure(repo, line, research)
    assert list(line_figure.data[0].x) == list(range(2015, 2026))
    assert tuple(line_figure.data[0].y) == (100, 86, 77, 66, 53, 44, 35, 29, 21, 16, 11)
    assert not line_figure.data[0].connectgaps
    assert line_figure.layout.paper_bgcolor == "#101A29"
    assert line_figure.data[0].line.color == "#38BDF8"
    assert line_figure.data[0].line.width == 5
    assert line_figure.layout.xaxis.tickfont.color == "#94A3B8"
    assert any("−89%" == annotation.text for annotation in line_figure.layout.annotations)
    bar_figure = build_figure(repo, bar, research)
    assert list(bar_figure.data[0].y) == [12, 22, 39, 65, 100, 75, 31, 20, 26, 34]
    assert bar_figure.layout.yaxis.rangemode == "tozero"
    assert bar_figure.data[0].marker.color[4] == "#F59E0B"
    assert bar_figure.data[0].marker.pattern.shape[4] == "/"
    histogram_figure = build_figure(repo, hist, research)
    height = list(histogram_figure.data[0].y)
    assert sum(height) == pytest.approx(100)
    assert height == [1, 2, 5, 9, 15, 19, 18, 14, 9, 5, 2, 1]
    assert histogram_figure.layout.shapes[0].x0 == pytest.approx(45.8333)
    assert histogram_figure.layout.shapes[0].line.dash == "dash"


def test_t08_index_gaps_and_histogram_density(tmp_path):
    line, _, hist = chart_fixture()
    data = tmp_path / "line.csv"
    data.write_text("year,index\n2025,2\n2015,4\n2020,\n")
    line["transform"] = {"type": "index", "base_x": "2015", "description": "Set 2015 to 100"}
    assert series(line, data) == ([2015, 2020, 2025], [100.0, None, 50.0])
    data.write_text("outcome\n1\n2\n3\n6\n")
    hist["bin_edges"] = [0, 3, 6]
    hist["y"]["measure"] = "density"
    edges, values, counts, med = histogram(hist, data)
    assert counts == [2, 2]
    assert sum(value * 3 for value in values) == 1
    assert med == 2.5


def test_t10_local_cover_and_preserved_artwork(repo, artwork):
    draft = open_draft(repo)
    write_plan(draft)
    draft.validate_plan()
    write_approval(draft, "plan")
    source = artwork.read_bytes()
    result = draft.compose_cover(artwork)
    path = draft.folder / "cover.jpg"
    assert artwork.read_bytes() == source
    assert (result["id"], result["type"]) == ("L001", "literature_review")
    assert len(result["artifacts"]) == 1
    image = inspect_file(path)
    assert (image.format, image.width, image.height) == ("JPEG", 1920, 1080)
    assert path.stat().st_size <= MAX_IMAGE_BYTES
    with Image.open(path) as rendered:
        assert rendered.getpixel((4, 4)) == pytest.approx((16, 26, 41), abs=3)
        assert any(red > 185 and 120 < green < 145 and 75 < blue < 105
                   for red, green, blue in rendered.crop((1360, 49, 1833, 105)).get_flattened_data())


def test_reference_cover_composites_only_the_approved_brand_header(repo, monkeypatch):
    draft = open_draft(repo)
    write_plan(draft)
    header = repo / "work" / "brand.png"
    artwork = repo / "work" / "reference-canvas.png"
    Image.new("RGB", (192, 48), (250, 212, 0)).save(header)
    Image.new("RGB", (1536, 864), (3, 21, 43)).save(artwork)
    plan = draft.folder / "article_plan.md"
    before, _, remainder = plan.read_text().partition("```cover\n")
    raw_copy, _, after = remainder.partition("```")
    copy = json.loads(raw_copy)
    copy.update(layout="reference", subtitle="", description="", callouts=["One", "Two"])
    copy["brand_header"] = {
        "credit": "Synthetic approved original", "sha256": file_sha256(header),
        "x": 0.05, "y": 0.04, "width": 0.10,
    }
    plan.write_text(f"{before}```cover\n{json.dumps(copy)}\n```{after}")
    draft.validate_plan()
    write_approval(draft, "plan")

    with pytest.raises(EditorialError, match="original brand header"):
        draft.compose_cover(artwork, brand_header=artwork)
    with pytest.raises(EditorialError, match="original brand header"):
        draft.compose_cover(artwork)

    monkeypatch.chdir(repo)
    assert main(["compose-cover", "L001", "--artwork", str(artwork), "--brand-header", str(header)]) == 0
    cover = draft.folder / "cover.jpg"
    assert cover.stat().st_size < 1_000_000
    with Image.open(cover) as image:
        assert (image.format, image.size) == ("JPEG", (1920, 1080))
        assert image.getpixel((150, 65)) == pytest.approx((250, 212, 0), abs=3)
        assert image.getpixel((400, 65)) == pytest.approx((3, 21, 43), abs=3)
    assert copy["brand_header"]["sha256"] == file_sha256(header)


def test_cover_scene_uses_the_approved_background(repo, artwork):
    draft = open_draft(repo)
    write_plan(draft)
    scene = repo / "work" / "scene.png"
    Image.new("RGB", (1920, 1080), (67, 52, 75)).save(scene)
    plan = draft.folder / "article_plan.md"
    contents = plan.read_text()
    start = contents.index("```cover\n") + len("```cover\n")
    stop = contents.index("\n```", start)
    copy = approved_cover_copy(contents, draft.id)
    copy["scene_artwork"] = {"credit": "Synthetic scene fixture", "sha256": file_sha256(scene)}
    plan.write_text(contents[:start] + json.dumps(copy) + contents[stop:])
    draft.validate_plan()
    write_approval(draft, "plan")
    with pytest.raises(EditorialError, match="included in the approved cover plan"):
        draft.compose_cover(artwork)
    with pytest.raises(EditorialError, match="does not accept background data charts"):
        draft.compose_cover(artwork, background_chart=scene, scene_artwork=scene)
    draft.validate_plan()
    write_approval(draft, "plan")
    result = draft.compose_cover(artwork, scene_artwork=scene)
    assert result["status"] == "ASSETS_READY"
    assert "Synthetic scene fixture" in result["artifacts"][0]["attribution"]
    with Image.open(draft.folder / "cover.jpg") as rendered:
        assert rendered.getpixel((1736, 210)) == pytest.approx((48, 42, 62), abs=4)
        assert rendered.getpixel((1736, 210)) == pytest.approx(rendered.getpixel((1736, 230)), abs=3)


@pytest.mark.parametrize("kind", ["revision", "missing_gate", "not_verified", "placeholder_source"])
def test_t15_missing_current_pass_blocks_final(repo, artwork, kind):
    draft, digest = _draft_with_no_figures(repo, artwork)
    kwargs = {
        "revision": {"status": "REVISION_REQUIRED", "gate_status": "FAIL"},
        "missing_gate": {"gates": GATES[:-1]},
        "not_verified": {"gate_status": "NOT_VERIFIED"},
        "placeholder_source": {},
    }[kind]
    write_review(draft, digest, **kwargs)
    make_distribution(draft.folder)
    with pytest.raises(EditorialError):
        draft.finalize()
    assert draft.manifest["status"] == "ARTICLE_DRAFT"
    assert draft.manifest["approvals"]["final"] is None


def test_reviewer_reject_requires_corrected_research(repo, artwork):
    draft, digest = _draft_with_no_figures(repo, artwork)
    (draft.folder / "research_requests.md").write_text("F01: approved synthetic input needs correction.\n")
    write_review(draft, digest, status="REJECT", gate_status="FAIL")
    assert draft.record_review()["status"] == "BLOCKED"
    assert "research_requests.md" in draft.status()["reason"]
    with pytest.raises(EditorialError, match="corrected"):
        draft.validate_plan()
    with pytest.raises(EditorialError, match="corrected"):
        draft.reimport()
    source = repo / "input" / "L001" / "data" / "line.csv"
    source.write_bytes(source.read_bytes() + b"\n")
    assert draft.reimport()["status"] == "IMPORTED"


def test_t20_complete_cli_demo_t14_t16_t19(repo, artwork, monkeypatch, capsys):
    monkeypatch.chdir(repo)
    assert main(["validate-input", "input/L001"]) == 0
    assert main(["init-publication", "input/L001"]) == 0
    draft = Publication(repo, "L001")
    specs = chart_fixture()
    write_plan(draft, specs)
    assert main(["validate-plan", "L001"]) == 0
    draft = Publication(repo, "L001")
    assert draft.manifest["status"] == "PLAN_DRAFT"
    write_approval(draft, "plan")

    assert main(["render-charts", "L001"]) == 0, capsys.readouterr().err
    assert main(["compose-cover", "L001", "--artwork", str(artwork)]) == 0
    draft = Publication(repo, "L001")
    assert draft.manifest["status"] == "ASSETS_READY"
    make_article(draft, specs)
    assert main(["export-html", "L001"]) == 0
    draft = Publication(repo, "L001")
    tree = file_tree(draft.folder)
    digest = checks.article_content_hash(tree, specs)
    document = tree["article.html"].read_text()
    for spec in specs:
        key = spec["id"]
        assert f'charts/{key}.png' in document and f'charts/{key}.html' in document
        assert spec["alt_text"] in document and spec["caption"] in document
        for suffix, fmt in (("png", "PNG"), ("svg", "SVG")):
            path = tree[f"charts/{key}.{suffix}"]
            info = inspect_file(path)
            dimensions = (1800, 1200) if suffix == "png" else (1200, 800)
            assert (info.format, info.width, info.height) == (fmt, *dimensions)
            assert path.stat().st_size <= MAX_IMAGE_BYTES
        interaction = tree[f"charts/{key}.html"].read_text()
        assert "Plotly.newPlot" in interaction and json.dumps(NOTICE)[1:-1] in interaction
        assert not re.search(r'<script[^>]+src=', interaction, re.IGNORECASE)
    assert main(["validate-images"]) == 0

    write_review(draft, digest)
    assert main(["record-review", "L001"]) == 1
    assert "Synthetic or placeholder sources" in capsys.readouterr().err
    # The test alone substitutes the independent scientific source check.
    monkeypatch.setattr(checks, "assert_publishable_sources", lambda research: None)
    assert main(["record-review", "L001"]) == 0
    make_distribution(draft.folder)
    assert read_json(draft.folder / "suggested_mentions.json") == []
    assert main(["validate-publication", "L001"]) == 0
    assert main(["finalize-publication", "L001"]) == 1

    draft = Publication(repo, "L001")
    assert draft.manifest["status"] == "DISTRIBUTION_READY"
    before = draft.manifest["package_hash"]
    write_approval(draft, "final")
    announcement = draft.folder / "linkedin_post.md"
    announcement.write_text(announcement.read_text() + "\nUpdated synthetic distribution notes.\n")
    assert main(["finalize-publication", "L001"]) == 1
    draft = Publication(repo, "L001")
    assert draft.manifest["package_hash"] != before
    assert draft.manifest["approvals"]["final"] is None
    references = draft.folder / "references.md"
    references.write_text(references.read_text() + "\nSynthetic bibliography note.\n")
    assert main(["validate-publication", "L001"]) == 1
    assert "Quality report does not cover" in capsys.readouterr().err
    assert Publication(repo, "L001").manifest["status"] == "ARTICLE_DRAFT"

    draft = Publication(repo, "L001")
    digest = checks.article_content_hash(file_tree(draft.folder), specs)
    write_review(draft, digest)
    assert main(["record-review", "L001"]) == 0
    assert main(["validate-publication", "L001"]) == 0
    draft = Publication(repo, "L001")
    write_approval(draft, "final")
    assert main(["finalize-publication", "L001"]) == 0
    assert main(["validate-publication", "L001"]) == 0
    final = Publication(repo, "L001")
    tree = file_tree(final.folder)
    assert final.manifest["status"] == "APPROVED"
    assert final.manifest["package_hash"] == hash_paths({
        name: path for name, path in tree.items() if name != "manifest.yaml"
    })[0]
    assert final.manifest["reviewed_content_hash"] == digest
    assert main(["render-charts", "L001"]) == 1
    assert not git(repo, "ls-files", "--", "input", "work")
    snapshot = final.path.read_bytes()
    version = init_publication(repo, repo / "input" / "L001", version=2)
    assert version["publication_version"] == 2
    assert final.path.read_bytes() == snapshot
