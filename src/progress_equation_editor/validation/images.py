"""Protected byte-limit and image-storage policy for files and Git blobs."""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile

from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException
from PIL import Image, UnidentifiedImageError
from xml.etree.ElementTree import ParseError

from .files import EditorialError

MAX_IMAGE_BYTES = 1_000_000
LFS_POINTER = b"version https://git-lfs.github.com/spec/v1"
SVG_NS = "{http://www.w3.org/2000/svg}"
SVG_START = re.compile(rb"<(?:[\w.-]+:)?svg(?:\s|/?>)", re.IGNORECASE)
DATA_IMAGE = re.compile(rb"data:image/[a-z+.-]+(?:;[a-z0-9=+.-]+)*,[^\s\"'<>]{8}", re.IGNORECASE)
ENCODED_IMAGE_PREFIX = re.compile(
    rb"(?:iVBORw0KGgo|/9j/|R0lGOD[dl]|UklGR|Qk[0-9A-Za-z]|PHN2Zy|PD94bWw|AAABAA)",
)
EXTRA_IMAGE_SUFFIXES = {".svg", ".svgz", ".avif", ".heic", ".heif", ".jxl"}
RASTER_MARKERS = (
    b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a", b"BM",
    b"II*\x00", b"MM\x00*", b"\x00\x00\x01\x00", b"\x00\x00\x02\x00",
    b"\x00\x00\x00\x0cjP  \r\n\x87\n", b"\xff\x0a", b"II+\x00", b"MM\x00+",
)


@dataclass(frozen=True)
class ImageInfo:
    format: str
    width: int | None
    height: int | None


def check_limit(size: int, label: str) -> None:
    if size > MAX_IMAGE_BYTES:
        raise EditorialError(f"{label}: {size} bytes exceeds {MAX_IMAGE_BYTES}")


def _looks_raster(data: bytes) -> bool:
    return (
        data.startswith(RASTER_MARKERS)
        or (data.startswith(b"RIFF") and data[8:12] == b"WEBP")
        or (data[4:8] == b"ftyp" and data[8:12] in {b"avif", b"avis", b"heic", b"heix", b"mif1"})
    )


def _svg_root(data: bytes):
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            head = data.decode("utf-16").encode()
        except UnicodeError:
            return False
    else:
        head = data
    # Look only at the first actual element. Ignore declarations and leading comments.
    head = re.sub(rb"^\s*(?:<\?.*?\?>\s*|<!--.*?-->\s*)+", b"", head.lstrip(b"\xef\xbb\xbf"), flags=re.DOTALL)
    return bool(SVG_START.match(head)) or (head.lstrip().startswith(b"<!DOCTYPE") and bool(SVG_START.search(head)))


def _svg_info(data: bytes, label: str) -> ImageInfo:
    try:
        root = fromstring(data, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    except (ParseError, DefusedXmlException, ValueError):
        raise EditorialError(f"{label}: unsafe or invalid SVG XML") from None
    if root.tag not in {f"{SVG_NS}svg", "svg"}:
        raise EditorialError(f"{label}: SVG root element is missing")
    for element in root.iter():
        tag = element.tag.rsplit("}", 1)[-1].lower()
        if tag in {"script", "foreignobject", "iframe", "object", "embed", "animate", "set", "animatetransform"}:
            raise EditorialError(f"{label}: active SVG content is forbidden")
        values = [element.text or ""] if tag == "style" else []
        for field, value in element.attrib.items():
            name = field.rsplit("}", 1)[-1].lower()
            if name.startswith("on") or (name in {"href", "src"} and not value.startswith("#")):
                raise EditorialError(f"{label}: external or active SVG reference")
            values.append(value)
        for value in values:
            references = re.findall(r"url\(\s*['\"]?([^)'\"]+)", value, re.IGNORECASE)
            if "@import" in value.lower() or any(not ref.strip().startswith("#") for ref in references):
                raise EditorialError(f"{label}: external SVG resource")
    dimensions = []
    for field in ("width", "height"):
        value = root.get(field, "")
        match = re.fullmatch(r"([0-9]+)(?:\.0+)?(?:px)?", value)
        dimensions.append(int(match[1]) if match else None)
    if None in dimensions and root.get("viewBox"):
        try:
            _, _, width, height = (float(value) for value in root.get("viewBox").replace(",", " ").split())
            if width > 0 and height > 0 and width.is_integer() and height.is_integer():
                dimensions = [int(width), int(height)]
        except (ValueError, OverflowError):
            raise EditorialError(f"{label}: invalid SVG viewBox") from None
    return ImageInfo("SVG", *dimensions)


class _ImageHTML(HTMLParser):
    def handle_starttag(self, tag, attrs):
        if tag == "svg":
            raise EditorialError("Inline SVG images are forbidden in HTML")
        if any(value and value.lstrip().lower().startswith("data:") for _, value in attrs):
            raise EditorialError("Embedded data URLs are forbidden in HTML")


def _check_embeddings(data: bytes, path: str) -> None:
    if DATA_IMAGE.search(data):
        raise EditorialError(f"{path}: embedded image data URI is forbidden")
    for match in ENCODED_IMAGE_PREFIX.finditer(data):
        chunk = data[match.start():match.start() + 128]
        encoded = re.match(rb"[A-Za-z0-9+/]{16,128}", chunk)
        if encoded:
            sample = encoded[0][:len(encoded[0]) // 4 * 4]
            try:
                decoded = base64.b64decode(sample, validate=True)
            except binascii.Error:
                continue
            if _looks_raster(decoded) or _svg_root(decoded):
                raise EditorialError(f"{path}: base64-embedded image is forbidden")
    if Path(path).suffix.lower() in {".html", ".htm"}:
        try:
            parser = _ImageHTML()
            parser.feed(data.decode("utf-8-sig"))
            parser.close()
        except (UnicodeError, EditorialError):
            raise EditorialError(f"{path}: invalid HTML encoding or embedded image") from None


def inspect_bytes(data: bytes, path: str, *, check_archive: bool = True) -> ImageInfo | None:
    if data.startswith(LFS_POINTER):
        raise EditorialError(f"{path}: Git LFS pointers are forbidden")
    suffix = Path(path).suffix.lower()
    raster_suffixes = Image.registered_extensions()
    expected_format = raster_suffixes.get(suffix)
    if _svg_root(data) or suffix == ".svg":
        check_limit(len(data), path)
        if suffix != ".svg":
            raise EditorialError(f"{path}: SVG content must use the .svg extension")
        info = _svg_info(data, path)
        _check_embeddings(data, path)
        return info
    if _looks_raster(data) or expected_format or suffix in EXTRA_IMAGE_SUFFIXES:
        check_limit(len(data), path)
    try:
        with Image.open(BytesIO(data)) as image:
            check_limit(len(data), path)
            if image.format != expected_format:
                raise EditorialError(f"{path}: raster content does not match the file extension")
            info = ImageInfo(image.format, image.width, image.height)
            image.verify()
        with Image.open(BytesIO(data)) as image:
            for index in range(getattr(image, "n_frames", 1)):
                image.seek(index)
                image.load()
        return info
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError, ValueError) as exc:
        if isinstance(exc, EditorialError):
            raise
        if _looks_raster(data) or expected_format or suffix in EXTRA_IMAGE_SUFFIXES:
            raise EditorialError(f"{path}: image cannot be decoded") from None

    if data.startswith((b"PK\x03\x04", b"PK\x05\x06")):
        if not check_archive:
            raise EditorialError(f"{path}: nested archives are forbidden")
        try:
            with ZipFile(BytesIO(data)) as archive:
                for entry in archive.infolist():
                    if entry.is_dir():
                        continue
                    with archive.open(entry) as stream:
                        payload = stream.read(MAX_IMAGE_BYTES + 1)
                    try:
                        info = inspect_bytes(payload, entry.filename, check_archive=False)
                    except EditorialError as exc:
                        raise EditorialError(f"{path}: archive entry rejected ({exc})") from None
                    if info is not None:
                        raise EditorialError(f"{path}: archived images are forbidden")
        except (BadZipFile, OSError, RuntimeError, NotImplementedError):
            raise EditorialError(f"{path}: cannot inspect archive") from None
    _check_embeddings(data, path)
    return None


def inspect_file(path: Path, label: str | None = None) -> ImageInfo | None:
    if path.is_symlink() or not path.is_file():
        raise EditorialError(f"{label or path.name}: expected a regular file")
    name = label or path.name
    if Path(name).suffix.lower() in Image.registered_extensions().keys() | EXTRA_IMAGE_SUFFIXES:
        check_limit(path.stat().st_size, name)
    return inspect_bytes(path.read_bytes(), name)
