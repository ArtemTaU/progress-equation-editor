import pytest

from conftest import chart_fixture, dump, open_draft, write_approval, write_plan
from progress_equation_editor.cli import main
from progress_equation_editor.pipeline import Publication, init_publication
from progress_equation_editor.validation.files import EditorialError, read_yaml


def test_t05_input_mutation_blocks_and_requires_reimport(repo):
    draft = open_draft(repo)
    write_plan(draft)
    draft.validate_plan()
    write_approval(draft, "plan")
    draft.validate_plan()
    source = repo / "input" / "L001" / "data" / "line.csv"
    source.write_bytes(source.read_bytes() + b"\n")
    with pytest.raises(EditorialError, match="hash changed"):
        draft.render_charts()
    assert draft.status()["status"] == "BLOCKED"
    assert "reimport" in draft.status()["reason"]
    assert draft.manifest["approvals"] == {"plan": None, "final": None}
    with pytest.raises(EditorialError, match="reimport"):
        draft.validate_plan()
    assert draft.reimport()["status"] == "IMPORTED"


def test_t06_editing_cannot_start_without_plan_approval(repo, monkeypatch, capsys):
    monkeypatch.chdir(repo)
    assert main(["init-publication", "input/L001"]) == 0
    draft = Publication(repo, "L001")
    write_plan(draft)
    assert main(["validate-plan", "L001"]) == 0
    assert main(["render-charts", "L001"]) == 1
    assert "actual author approval" in capsys.readouterr().err
    assert not (draft.folder / "charts").exists()


@pytest.mark.parametrize("edited", ["plan", "standards"])
def test_t07_stale_plan_approval(repo, edited):
    draft = open_draft(repo)
    write_plan(draft)
    draft.validate_plan()
    write_approval(draft, "plan")
    if edited == "plan":
        path = draft.folder / "article_plan.md"
    else:
        path = repo / "standards" / "writing_style.md"
    path.write_text(path.read_text() + "\nChanged in test.\n")
    with pytest.raises(EditorialError, match="approval|reapprove"):
        draft.render_charts()
    assert draft.manifest["status"] == "PLAN_DRAFT"
    assert draft.manifest["approvals"] == {"plan": None, "final": None}


def test_t09_no_required_data_is_blocked(repo):
    draft = open_draft(repo)
    specs = chart_fixture()[:1]
    specs[0]["data"] = "unavailable.csv"
    write_plan(draft, specs)
    with pytest.raises(EditorialError, match="missing approved chart data"):
        draft.validate_plan()
    assert draft.status()["status"] == "BLOCKED"
    assert not (draft.folder / "charts").exists()


def test_t18_repeated_init_does_not_replace(repo):
    draft = open_draft(repo)
    original = draft.path.read_bytes()
    with pytest.raises(EditorialError, match="already exists"):
        init_publication(repo, repo / "input" / "L001")
    assert draft.path.read_bytes() == original


@pytest.mark.parametrize("attempted", ["force", "skip-review", "auto-approve"])
def test_release_has_no_override(attempted):
    with pytest.raises(SystemExit) as exc:
        main(["finalize-publication", "L001", f"--{attempted}"])
    assert exc.value.code != 0
