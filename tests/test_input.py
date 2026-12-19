from pathlib import Path
import shutil

from jsonschema import Draft202012Validator
import pytest

from conftest import dump
from progress_equation_editor.pipeline import Publication, init_publication
from progress_equation_editor.validation.contracts import validate_input
from progress_equation_editor.validation.files import EditorialError, read_json, read_yaml, write_yaml


def test_t01_valid_minimal_package_and_schemas(repo):
    for path in (repo / "schemas").glob("*.json"):
        Draft202012Validator.check_schema(read_json(path))
    folder = repo / "input" / "L001"
    shutil.rmtree(folder / "data")
    dump(folder / "findings.json", [{"id": "F01", "claim": "SYNTHETIC — NOT FOR PUBLICATION", "sources": ["S01"]}])
    package = validate_input(repo, folder)
    assert package.manifest.research_version == "1.0"
    assert set(package.files) == {"manifest.yaml", "findings.json", "sources.json"}
    assert len(package.input_hash) == 64


def test_information_package_keeps_type_through_import(repo):
    source = repo / "input" / "L001"
    folder = source.with_name("I001")
    source.rename(folder)
    path = folder / "manifest.yaml"
    manifest = read_yaml(path)
    write_yaml(path, {**manifest, "id": "I001"})
    with pytest.raises(EditorialError):
        validate_input(repo, folder)
    write_yaml(path, {**manifest, "id": "I001", "type": "information"})
    init_publication(repo, folder)
    assert Publication(repo, "I001").manifest["type"] == "information"


@pytest.mark.parametrize("invalid", [
    "zero_id", "wrong_type", "legacy_id", "missing_key", "extra_key", "duplicate_yaml",
    "duplicate_json", "status", "float_version", "duplicate_finding", "duplicate_source",
    "duplicate_topic", "explicit_null", "relative_url",
])
def test_t02_invalid_input_contract(repo, invalid):
    folder = repo / "input" / "L001"
    manifest_path = folder / "manifest.yaml"
    findings_path = folder / "findings.json"
    sources_path = folder / "sources.json"
    manifest = read_yaml(manifest_path)
    findings = read_json(findings_path)
    sources = read_json(sources_path)
    if invalid == "duplicate_yaml":
        with manifest_path.open("a", encoding="utf-8") as file:
            file.write("status: approved\n")
    elif invalid == "duplicate_json":
        findings_path.write_text('[{"id":"F01","id":"F02","claim":"x","sources":["S01"]}]')
    else:
        if invalid == "zero_id":
            manifest["id"] = "L000"
        elif invalid == "wrong_type":
            manifest["type"] = "research"
        elif invalid == "legacy_id":
            manifest["id"] = "B01"
        elif invalid == "missing_key":
            manifest.pop("research_ref")
        elif invalid == "extra_key":
            manifest["owner"] = "Somebody"
        elif invalid == "status":
            manifest["status"] = "draft"
        elif invalid == "float_version":
            manifest["research_version"] = 1.0
        elif invalid == "duplicate_finding":
            findings.append({**findings[0], "claim": "Same identifier"})
        elif invalid == "duplicate_source":
            sources.append({**sources[0], "citation": "Same identifier"})
        elif invalid == "duplicate_topic":
            manifest["topics"] *= 2
        elif invalid == "explicit_null":
            findings[0]["limitation"] = None
        else:
            sources[0]["url"] = "/missing"
        write_yaml(manifest_path, manifest)
        dump(findings_path, findings)
        dump(sources_path, sources)
    with pytest.raises(EditorialError):
        validate_input(repo, folder)


@pytest.mark.parametrize("change", [{"sources": ["S99"]}, {"data": "missing.csv"}])
def test_t03_missing_relationships(repo, change):
    folder = repo / "input" / "L001"
    path = folder / "findings.json"
    findings = read_json(path)
    findings[0].update(change)
    dump(path, findings)
    with pytest.raises(EditorialError, match="unknown source|missing approved data"):
        validate_input(repo, folder)


@pytest.mark.parametrize("value", ["/tmp/data.csv", "../data.csv", "nested/../data.csv", "C:\\data.csv"])
def test_t04_unsafe_relative_path(repo, value):
    folder = repo / "input" / "L001"
    path = folder / "findings.json"
    findings = read_json(path)
    findings[0]["data"] = value
    dump(path, findings)
    with pytest.raises(EditorialError):
        validate_input(repo, folder)


def test_t04_escaping_symlink(repo):
    folder = repo / "input" / "L001"
    source = folder / "data" / "line.csv"
    outside = repo / "outside.csv"
    source.rename(outside)
    source.symlink_to(outside)
    with pytest.raises(EditorialError, match="escapes"):
        validate_input(repo, folder)


def test_t04_safe_nested_parquet(repo):
    import pyarrow as pa
    import pyarrow.parquet as pq

    from progress_equation_editor.charts.data import read_columns

    folder = repo / "input" / "L001"
    nested = folder / "data" / "nested"
    nested.mkdir()
    target = nested / "example.parquet"
    pq.write_table(pa.table({"year": [2024, 2025], "count": [1, 2]}), target)
    link = folder / "data" / "example.parquet"
    link.symlink_to(Path("nested") / target.name)
    path = folder / "findings.json"
    findings = read_json(path)
    findings[0]["data"] = "nested/example.parquet"
    dump(path, findings)
    package = validate_input(repo, folder)
    assert "data/example.parquet" in package.files
    assert read_columns(package.files["data/nested/example.parquet"], ["year", "count"]) == [(2024, 1), (2025, 2)]
