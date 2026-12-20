"""Protected schemas and Research Package validation."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, TypeAdapter, ValidationError
from pydantic import model_validator

from .files import EditorialError, file_tree, hash_paths, read_json, read_yaml, relative_parts

TYPE_BY_PREFIX = {
    "L": "literature_review",
    "R": "research",
    "G": "general",
    "P": "programming",
    "I": "information",
}
TYPE_NAMES = {
    "literature_review": "Literature Review",
    "research": "Research",
    "general": "General",
    "programming": "Programming",
    "information": "Information",
}
PUBLICATION_NAME = re.compile(r"([LRGPI](?!000)[0-9]{3})(?:-v([2-9]|[1-9][0-9]+))?")


def nonblank(value: str) -> str:
    if not value.strip():
        raise ValueError("Empty text")
    return value


def web_url(value: str) -> str:
    url = urlsplit(value)
    if (
        url.scheme not in {"http", "https"} or not url.hostname
        or url.username is not None or any(c.isspace() or ord(c) < 32 for c in value)
        or "\\" in value
    ):
        raise ValueError("Expected absolute HTTP(S) URL")
    _ = url.port
    return value


Text = Annotated[str, AfterValidator(nonblank)]
URL = Annotated[str, AfterValidator(web_url)]
FindingID = Annotated[str, Field(pattern=r"^F[0-9]{2,}$")]
SourceID = Annotated[str, Field(pattern=r"^S[0-9]{2,}$")]
Topic = Annotated[str, Field(pattern=r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class ResearchManifest(StrictModel):
    id: Annotated[str, Field(pattern=r"^[LRGPI][0-9]{3}$")]
    title: Text
    type: Literal["literature_review", "research", "general", "programming", "information"]
    topics: Annotated[list[Topic], Field(min_length=1)]
    research_version: Text
    research_ref: Text
    status: Literal["approved"]

    @model_validator(mode="after")
    def check_identity(self):
        if self.id[1:] == "000" or TYPE_BY_PREFIX[self.id[0]] != self.type:
            raise ValueError("Invalid publication identity")
        if len(set(self.topics)) != len(self.topics):
            raise ValueError("Repeated topic")
        return self


class Finding(StrictModel):
    id: FindingID
    claim: Text
    sources: Annotated[list[SourceID], Field(min_length=1)]
    data: Text | None = None
    limitation: Text | None = None

    @model_validator(mode="after")
    def check_finding(self):
        if self.data is not None:
            relative_parts(self.data)
        if any(getattr(self, field) is None for field in {"data", "limitation"} & self.model_fields_set):
            raise ValueError("Omit absent optional fields")
        if len(set(self.sources)) != len(self.sources):
            raise ValueError("Repeated source in finding")
        return self


class Source(StrictModel):
    id: SourceID
    citation: Text
    url: URL
    locator: Text | None = None

    @model_validator(mode="after")
    def check_locator(self):
        if "locator" in self.model_fields_set and self.locator is None:
            raise ValueError("Omit absent locator")
        return self


@dataclass(frozen=True)
class ResearchPackage:
    root: Path
    manifest: ResearchManifest
    findings: dict[str, Finding]
    sources: dict[str, Source]
    files: dict[str, Path]
    input_hash: str


def validate_schema(root: Path, name: str, value, *, definition: str | None = None):
    schema = read_json(root / "schemas" / f"{name}.json")
    if definition is not None:
        schema = {
            "$schema": schema["$schema"],
            "$defs": schema["$defs"],
            "$ref": f"#/$defs/{definition}",
        }
    try:
        error = next(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value), None)
    except (RecursionError, TypeError):
        raise EditorialError(f"{name}: invalid nested value") from None
    if error is not None:
        location = ".".join(str(part) for part in error.absolute_path) or "(root)"
        raise EditorialError(f"{name}: invalid {definition or 'document'} at {location} ({error.validator})")
    return value


def unique_by(items, attribute: str, context: str):
    indexed = {}
    for item in items:
        key = item[attribute] if isinstance(item, dict) else getattr(item, attribute)
        if key in indexed:
            raise EditorialError(f"{context}: duplicate {attribute}")
        indexed[key] = item
    return indexed


def publication_identity(name: str) -> tuple[str, int]:
    match = PUBLICATION_NAME.fullmatch(name)
    if not match:
        raise EditorialError("Invalid publication ID or versioned folder name")
    return match[1], int(match[2]) if match[2] else 1


def validate_input(repository: Path, folder: Path) -> ResearchPackage:
    paths = file_tree(folder, follow_inside=True)
    required = {"manifest.yaml", "findings.json", "sources.json"}
    if not required <= paths.keys():
        raise EditorialError("Input must contain manifest.yaml, findings.json and sources.json")
    for path in paths.keys() - required:
        if not path.startswith("data/") or Path(path).suffix.lower() not in {".csv", ".parquet"}:
            raise EditorialError("Research Package extras must be CSV or Parquet within data/")

    manifest = validate_schema(repository, "research_package", read_yaml(paths["manifest.yaml"]))
    findings = validate_schema(
        repository, "research_package", read_json(paths["findings.json"]), definition="findings"
    )
    sources = validate_schema(
        repository, "research_package", read_json(paths["sources.json"]), definition="sources"
    )
    try:
        manifest = ResearchManifest.model_validate(manifest)
        findings = unique_by(TypeAdapter(list[Finding]).validate_python(findings), "id", "findings.json")
        sources = unique_by(TypeAdapter(list[Source]).validate_python(sources), "id", "sources.json")
    except (ValidationError, ValueError):
        raise EditorialError("Research Package failed typed validation or has repeated IDs") from None

    if folder.name != manifest.id:
        raise EditorialError("The package directory must match the manifest ID")
    for finding in findings.values():
        if not set(finding.sources) <= sources.keys():
            raise EditorialError(f"{finding.id}: unknown source")
        if finding.data is not None and f"data/{finding.data}" not in paths:
            raise EditorialError(f"{finding.id}: missing approved data")
    return ResearchPackage(folder, manifest, findings, sources, paths, hash_paths(paths)[0])


def validate_chart_specs(repository: Path, value, research: ResearchPackage):
    specs = validate_schema(repository, "chart_spec", value)
    unique_by(specs, "id", "chart_specs.json")
    expected = [f"fig_{index:02d}" for index in range(1, len(specs) + 1)]
    if [spec["id"] for spec in specs] != expected:
        raise EditorialError("List figures in consecutive publication order starting with fig_01")
    for spec in specs:
        relative_parts(spec["data"])
        if f"data/{spec['data']}" not in research.files:
            raise EditorialError(f"{spec['id']}: missing approved chart data")
        if not set(spec["finding_ids"]) <= research.findings.keys():
            raise EditorialError(f"{spec['id']}: unknown finding")
        findings = [research.findings[finding] for finding in spec["finding_ids"]]
        allowed_sources = {source for finding in findings for source in finding.sources}
        if not set(spec["source_ids"]) <= allowed_sources:
            raise EditorialError(f"{spec['id']}: sources must be linked to the chart findings")
        if not any(finding.data == spec["data"] for finding in findings):
            raise EditorialError(f"{spec['id']}: chart data must be linked to a referenced finding")
    return specs
