"""Exercise standalone figures through the existing publication stages."""

import json

from PIL import Image
import pytest

from conftest import chart_fixture, open_draft, write_approval, write_plan, write_review
from test_demo import make_article, make_distribution
from progress_equation_editor.validation import publication as checks
from progress_equation_editor.validation.files import EditorialError
from progress_equation_editor.validation.images import MAX_IMAGE_BYTES


def plan_images(draft, illustrations, charts=()):
    write_plan(draft, charts)
    path = draft.folder / "article_plan.md"
    path.write_text(path.read_text() + f"\n```images\n{json.dumps(illustrations)}\n```\n")


def png(path, color="navy"):
    Image.new("RGB", (40, 100), color).save(path)


@pytest.fixture
def illustrated_draft(repo, artwork):
    draft = open_draft(repo)
    plan_images(draft, [{"number": 1, "title": "Editorial workflow"}, {"number": 2, "title": "Output files"}])
    assert draft.validate_plan()["status"] == "PLAN_DRAFT"
    write_approval(draft, "plan")
    images = draft.folder / "images"
    images.mkdir()
    png(images / "fig_01.png")
    (images / "fig_02.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 100"/>')
    assert draft.compose_cover(artwork)["status"] == "ASSETS_READY"
    make_article(draft, [])
    article = draft.folder / "article.md"
    article.write_text(article.read_text() + "\n"
                       "![](images/fig_01.png)\n\n*Figure 1. Editorial workflow*\n\n"
                       "![Three output files](images/fig_02.svg)\nFIG. 02. Output files\n")
    return draft


def test_images_are_in_review_and_in_the_approved_package(illustrated_draft, monkeypatch):
    draft = illustrated_draft
    # The source approval bypass is confined to this synthetic fixture.
    monkeypatch.setattr(checks, "assert_publishable_sources", lambda research: None)
    initial = draft.export_html()
    html = (draft.folder / "article.html").read_text()
    assert 'src="images/fig_01.png" alt="Editorial workflow"' in html
    assert 'src="images/fig_02.svg" alt="Three output files"' in html
    write_review(draft, initial)
    assert draft.record_review()["status"] == "REVIEW_PASSED"
    make_distribution(draft.folder)
    assert draft.validate_publication()["status"] == "DISTRIBUTION_READY"

    png(draft.folder / "images/fig_01.png", "white")
    assert draft.status()["status"] == "ARTICLE_DRAFT"
    with pytest.raises(EditorialError, match="does not cover"):
        draft.record_review()
    updated = draft.export_html()
    assert updated != initial
    write_review(draft, updated)
    draft.record_review()
    artifacts = {item["path"]: item for item in draft.validate_publication()["artifacts"]}
    assert artifacts["images/fig_01.png"]["origin"] == "editorial"
    assert artifacts["images/fig_01.png"]["height"] == 100
    assert artifacts["images/fig_01.png"]["alt_text"] == "Editorial workflow"
    assert artifacts["images/fig_02.svg"]["alt_text"] == "Three output files"
    write_approval(draft, "final")
    assert draft.finalize()["status"] == "APPROVED"
    draft.verify_approved_snapshot()


def test_numbered_caption_must_match_its_own_image(illustrated_draft):
    draft = illustrated_draft
    article = draft.folder / "article.md"
    original = article.read_text()
    article.write_text(original.replace("Figure 1. Editorial workflow", "Figure 2. Editorial workflow")
                       + "\nFigure 1. Editorial workflow\n")
    with pytest.raises(EditorialError, match="fig_01.png: add its approved figure number and title"):
        draft.export_html()
    article.write_text(original.replace("![](images/fig_01.png)\n\n*Figure 1. Editorial workflow*\n", ""))
    with pytest.raises(EditorialError, match="Place the planned images.*fig_01.png"):
        draft.export_html()


def test_plan_rejects_number_collisions_and_invalid_titles(repo):
    draft = open_draft(repo)
    image = {"number": 1, "title": "Editorial workflow"}
    for illustrations, charts, message in (
        ([image, image], [], "duplicate number"),
        ([image], chart_fixture()[:1], "distinct figure numbers"),
        ([{"number": 1}], [], "image_spec"),
    ):
        plan_images(draft, illustrations, charts)
        with pytest.raises(EditorialError, match=message):
            draft.validate_plan()


def test_images_must_be_planned_and_pass_the_existing_byte_limit(illustrated_draft):
    draft = illustrated_draft
    unplanned = draft.folder / "images/fig_03.png"
    png(unplanned)
    with pytest.raises(EditorialError, match="missing from the approved plan"):
        draft.export_html()
    unplanned.unlink()
    (draft.folder / "images/fig_01.png").write_bytes(b"_" * (MAX_IMAGE_BYTES + 1))
    with pytest.raises(EditorialError, match="exceeds 1000000"):
        draft.export_html()
