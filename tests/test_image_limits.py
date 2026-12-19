import base64
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
import pytest

from conftest import git
from progress_equation_editor.covers.compose import optimize_jpeg
from progress_equation_editor.validation.files import EditorialError, read_yaml
from progress_equation_editor.validation.images import MAX_IMAGE_BYTES, inspect_bytes, inspect_file
from progress_equation_editor.validation.protection import validate_git_images


def svg(size):
    text = b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>'
    return text + b" " * (size - len(text))


def png():
    buffer = BytesIO()
    Image.new("RGB", (4, 4), "red").save(buffer, "PNG")
    return buffer.getvalue()


def test_t11_inclusive_limit(tmp_path):
    image = tmp_path / "figure.svg"
    image.write_bytes(svg(MAX_IMAGE_BYTES))
    assert inspect_file(image).format == "SVG"
    image.write_bytes(svg(MAX_IMAGE_BYTES + 1))
    with pytest.raises(EditorialError, match="1000001 bytes"):
        inspect_file(image)


def test_t12_rejects_mislabeled_raw_embedded_and_archived_image():
    image = png()
    lines = base64.b64encode(image)
    for payload, name in (
        (image, "disguised.json"),
        (image, "wrong.jpg"),
        (b'{"picture":"' + lines + b'"}', "hidden.json"),
        (b'<img src="data:' + b'image/png;base64,' + lines + b'">', "hidden.html"),
        (b"version https://git-lfs." + b"github.com/spec/v1\noid sha256:0000\nsize 1000001\n", "lfs.bin"),
    ):
        with pytest.raises(EditorialError):
            inspect_bytes(payload, name)
    archive = BytesIO()
    with ZipFile(archive, "w") as file:
        file.writestr("renamed.txt", image)
    with pytest.raises(EditorialError, match="archive"):
        inspect_bytes(archive.getvalue(), "hidden.zip")


def test_t12_index_blob_and_intermediate_commits(repo):
    base = git(repo, "rev-parse", "HEAD")
    path = repo / "large.svg"
    path.write_bytes(svg(MAX_IMAGE_BYTES + 1))
    git(repo, "add", "large.svg")
    path.write_bytes(svg(MAX_IMAGE_BYTES))
    with pytest.raises(EditorialError, match="1000001 bytes"):
        validate_git_images(repo)
    git(repo, "commit", "-qm", "Oversize blob")
    git(repo, "rm", "-f", "large.svg")
    git(repo, "commit", "-qm", "Remove oversize blob")
    with pytest.raises(EditorialError, match="1000001 bytes"):
        validate_git_images(repo, base=base, head="HEAD")


def test_safe_xml_rejects_entities_and_external_resources():
    for payload in (
        b'<!DOCTYPE svg [<!ENTITY x "x">]><svg>&x;</svg>',
        b'<svg><image href="https://example.com/image.jpg"/></svg>',
        b'<svg><style>@import "example.css"</style></svg>',
    ):
        with pytest.raises(EditorialError):
            inspect_bytes(payload, "unsafe.svg")


def test_t13_first_accepted_jpeg_and_preserved_original(repo):
    identity = read_yaml(repo / "standards" / "visual_identity.yaml")
    original = repo / "work" / "noisy-original.png"
    Image.effect_noise((1920, 1080), 110).convert("RGB").save(original, "PNG")
    assert original.stat().st_size > MAX_IMAGE_BYTES
    before = original.read_bytes()
    with Image.open(original) as image:
        result = optimize_jpeg(image, identity)
    assert original.read_bytes() == before
    assert len(result) <= MAX_IMAGE_BYTES
    info = inspect_bytes(result, "cover.jpg")
    assert (info.width, info.height) == (1920, 1080)
    with Image.open(BytesIO(result)) as image:
        assert image.info["progressive"]
        assert image.info["icc_profile"]
        assert not image.getexif()
    assert git(repo, "check-ignore", str(original.relative_to(repo)))
