from pathlib import Path

import pytest

from conftest import git
from progress_equation_editor.validation.files import EditorialError
from progress_equation_editor.validation.protection import validate_protection


@pytest.mark.parametrize("operation", ["modify", "rename", "delete", "add"])
def test_t17_protected_changes_rejected_locally(repo, operation):
    path = repo / "standards" / "editorial_policy.md"
    if operation == "modify":
        path.write_text(path.read_text() + "\nUnauthorized change\n")
        git(repo, "add", str(path))
    elif operation == "rename":
        git(repo, "mv", str(path), "renamed.md")
    elif operation == "delete":
        git(repo, "rm", str(path))
    else:
        new = path.with_name("new.md")
        new.write_text("A new protected policy")
        git(repo, "add", str(new))
    with pytest.raises(EditorialError, match="Author-protected"):
        validate_protection(repo)


def _approved_edition(repo, name="L001"):
    version = repo / "publications" / name
    version.mkdir(parents=True)
    (version / "manifest.yaml").write_text("status: APPROVED\n")
    (version / "article.md").write_text("Original file\n")
    git(repo, "add", "publications")
    git(repo, "commit", "-qm", "Approved baseline fixture")
    return version


def test_approved_information_edition_is_immutable(repo):
    version = _approved_edition(repo, "I001-v2")
    article = version / "article.md"
    article.write_text("Changed\n")
    git(repo, "add", str(article))
    with pytest.raises(EditorialError, match="Approved edition is immutable"):
        validate_protection(repo)


@pytest.mark.parametrize("operation", ["modify", "rename", "delete", "add"])
def test_t17_approved_edition_is_immutable(repo, operation):
    version = _approved_edition(repo)
    article = version / "article.md"
    if operation == "modify":
        article.write_text("Changed\n")
        git(repo, "add", str(article))
    elif operation == "rename":
        git(repo, "mv", str(article), "renamed.md")
    elif operation == "delete":
        git(repo, "rm", str(article))
    else:
        other = version / "extra.md"
        other.write_text("New file\n")
        git(repo, "add", str(other))
    with pytest.raises(EditorialError, match="Approved edition is immutable"):
        validate_protection(repo)
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "commit", "-qm", "Protected publication change fixture")
    with pytest.raises(EditorialError, match="approved edition"):
        validate_protection(repo, base=base, head="HEAD", review_protected=True)


def test_t17_git_policy_lists_standard_proposals_for_owner_review(repo):
    base = git(repo, "rev-parse", "HEAD")
    path = "standards/writing_style.md"
    with (repo / path).open("a") as out:
        out.write("\nChange requiring PR review.\n")
    git(repo, "add", path)
    git(repo, "commit", "-qm", "Proposal fixture")
    with pytest.raises(EditorialError, match="Author-protected"):
        validate_protection(repo, base=base, head="HEAD")
    assert validate_protection(repo, base=base, head="HEAD", review_protected=True)[
        "protected_paths_requiring_owner_review"
    ] == [path]


def test_input_cannot_be_added_even_for_protected_review(repo):
    git(repo, "add", "-f", "input/L001/manifest.yaml")
    with pytest.raises(EditorialError, match="read-only"):
        validate_protection(repo)
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "commit", "-qm", "Input fixture")
    with pytest.raises(EditorialError, match="read-only"):
        validate_protection(repo, base=base, head="HEAD", review_protected=True)
