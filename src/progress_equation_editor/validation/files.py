"""Strict readers, safe paths and canonical file hashing."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

import yaml


class EditorialError(ValueError):
    """A validation or workflow error safe to display in the CLI."""


class UniqueKeyLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in mapping:
                raise EditorialError("YAML contains a duplicate or non-string key")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def _unique_pairs(pairs):
    mapping = {}
    for key, value in pairs:
        if key in mapping:
            raise EditorialError("JSON contains a duplicate key")
        mapping[key] = value
    return mapping


def _reject_json_constant(value):
    raise EditorialError("JSON contains a nonfinite number")


def parse_json(content: str):
    try:
        return json.loads(
            content, object_pairs_hook=_unique_pairs, parse_constant=_reject_json_constant
        )
    except (ValueError, RecursionError):
        raise EditorialError("Invalid JSON or duplicate keys") from None


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise EditorialError(f"Cannot read UTF-8 file {path.name}") from None


def read_json(path: Path):
    try:
        return parse_json(read_text(path))
    except EditorialError as exc:
        raise EditorialError(f"{path.name}: {exc}") from None


def read_yaml(path: Path):
    try:
        return yaml.load(read_text(path), Loader=UniqueKeyLoader)
    except (yaml.YAMLError, EditorialError, RecursionError):
        raise EditorialError(f"{path.name}: invalid YAML or duplicate keys") from None


def relative_parts(path: str) -> tuple[str, ...]:
    if not isinstance(path, str) or re.search(r"[\\:\x00-\x1f\x7f]", path):
        raise EditorialError("Expected a safe relative POSIX file path")
    parts = tuple(path.split("/"))
    if any(part in {"", ".", ".."} for part in parts):
        raise EditorialError("Absolute paths, empty segments and traversal are forbidden")
    return parts


def contained_path(root: Path, relative: str, *, follow_inside: bool = False) -> Path:
    parts = relative_parts(relative)
    root = root.resolve(strict=True)
    path = root
    for part in parts:
        path = path / part
        if path.is_symlink() and not follow_inside:
            raise EditorialError("Symlinks are forbidden in editorial output")
        try:
            resolved = path.resolve(strict=True)
        except (OSError, RuntimeError):
            raise EditorialError("Referenced relative path is missing or cyclic") from None
        if not resolved.is_relative_to(root):
            raise EditorialError("Path escapes its package")
    return path


def file_tree(root: Path, *, follow_inside: bool = False) -> dict[str, Path]:
    """List regular files, rejecting escapes, symlink cycles and special files."""
    if not root.is_dir():
        raise EditorialError("Package directory is missing")
    if root.is_symlink():
        raise EditorialError("Package root cannot be a symlink")
    files = {}

    def visit(path: Path, parents: frozenset[Path]):
        relative = path.relative_to(root).as_posix()
        resolved = contained_path(root, relative, follow_inside=follow_inside).resolve()
        if path.is_dir():
            if resolved in parents:
                raise EditorialError("Directory symlink cycle")
            for child in path.iterdir():
                visit(child, parents | {resolved})
        elif path.is_file():
            files[relative] = path
        else:
            raise EditorialError("Package contains a special file")

    for child in root.iterdir():
        visit(child, frozenset({root.resolve()}))
    return files


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical_hash(hashes: dict[str, str]) -> str:
    encoded = json.dumps(sorted(hashes.items()), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def hash_paths(paths: dict[str, Path]) -> tuple[str, dict[str, str]]:
    hashes = {relative: file_sha256(path) for relative, path in paths.items()}
    return canonical_hash(hashes), hashes


def write_bytes(path: Path, content: bytes) -> None:
    if path.is_symlink():
        raise EditorialError("Refusing to overwrite a symlink")
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
        os.replace(temp_name, path)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def write_yaml(path: Path, data: Any) -> None:
    serialized = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    write_bytes(path, serialized.encode("utf-8"))
