"""Regression coverage for new spec variants and their publication exports."""

import csv

import pytest

from conftest import axis, chart_fixture, dump
from progress_equation_editor.charts.render import build_figure, render_chart
from progress_equation_editor.validation.contracts import validate_chart_specs, validate_input
from progress_equation_editor.validation.files import EditorialError, read_json
from progress_equation_editor.validation.images import inspect_bytes


def assert_single_wordmark(fig):
    mentions = [item for item in fig.layout.annotations
                if "the progress equation" in item.text.replace("\u2009", "").lower()]
    assert len(mentions) == 1
    assert mentions[0].y > 1


@pytest.fixture
def figures(repo):
    folder = repo / "input" / "L001"
    findings = read_json(folder / "findings.json")
    examples = [
        ("horizontal_stacked_bar", "Battery pack cost by chemistry",
         ("chemistry", "cells", "assembly"),
         [("LFP", 68, 23), ("NMC", 89, 26), ("NCA", 103, 27)],
         {"x": {"label": "Pack cost", "unit": "$/kWh"}, "y": axis("chemistry", "Chemistry", "type"),
          "category_order": ["LFP", "NMC", "NCA"],
          "series": [{"column": "cells", "label": "Cells"}, {"column": "assembly", "label": "Assembly"}]},
         "Cells make up most of the illustrative pack cost for all three chemistries."),
        ("scatter", "Battery cost and pack size", ("size", "cost"),
         [(35, 155), (42, 142), (46, 149), (52, 126), (59, 130), (65, 118),
          (75, 120), (80, 107), (95, 98), (104, 104), (112, 93)],
         {"x": axis("size", "Pack size", "kWh"), "y": axis("cost", "Pack cost", "$/kWh")},
         "Larger packs tend to cost less per kilowatt-hour in the illustrative sample."),
        ("heatmap", "Grid emissions by hour", ("hour", "day", "emissions"),
         [(hour, day, value) for day, values in [
             ("Mon", (365, 258, 431, 305)), ("Tue", (348, 220, 408, 297)),
             ("Wed", (382, 247, 459, 319)),
         ] for hour, value in zip(("06:00", "12:00", "18:00", "22:00"), values)],
         {"x": axis("hour", "Hour", "local time"), "y": axis("day", "Day", "weekday"),
          "z": axis("emissions", "Emissions", "g CO₂/kWh")},
         "In the illustrative grid, emissions are lowest at noon and highest at 18:00."),
        ("stats", "A four-hour storage project", ("metric", "value", "unit"),
         [("Rated power", 120, "MW"), ("Stored energy", 480, "MWh"), ("Duration", 4, "h")],
         {"metrics": {"label_column": "metric", "value_column": "value", "unit_column": "unit"}},
         "The illustrative project supplies 120 megawatts for four hours."),
        ("table", "Storage technology comparison", ("technology", "duration", "cost"),
         [("LFP", 4, 240), ("Flow battery", 8, 320), ("Pumped hydro", 12, 180)],
         {"columns": [{"column": "technology", "label": "Technology"},
                      {"column": "duration", "label": "Duration", "unit": "h"},
                      {"column": "cost", "label": "Cost", "unit": "$/kWh"}]},
         "Illustrative duration and capital cost for three storage technologies."),
    ]
    specs = []
    for index, (kind, title, columns, rows, properties, description) in enumerate(examples, start=1):
        data = folder / "data" / f"{kind}.csv"
        with data.open("w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows([columns, *rows])
        finding_id = f"F{index + 10:02d}"
        findings.append({"id": finding_id, "claim": description, "sources": ["S01"], "data": data.name})
        specs.append({
            **properties, "id": f"fig_{index:02d}", "type": kind, "finding_ids": [finding_id],
            "source_ids": ["S01"], "data": data.name, "title": title, "subtitle": "Illustrative data",
            "caption": description, "alt_text": description, "annotations": [],
        })
    dump(folder / "findings.json", findings)
    package = validate_input(repo, folder)
    return package, specs



def test_new_figures_render_in_all_publication_formats(repo, figures):
    package, specs = figures
    validate_chart_specs(repo, specs, package)
    previews = repo / "work" / "extended-charts"
    previews.mkdir()
    for spec in specs:
        fig = build_figure(repo, spec, package)
        assert_single_wordmark(fig)
        if spec["type"] == "horizontal_stacked_bar":
            assert tuple(fig.data[0].x) == (68, 89, 103)
            assert fig.data[0].orientation == "h"
        elif spec["type"] == "scatter":
            assert tuple(fig.data[0].y[:3]) == (155, 142, 149)
        elif spec["type"] == "heatmap":
            assert len(fig.layout.shapes) == 12
        elif spec["type"] == "stats":
            assert any(item.text == "<b>120 MW</b>" for item in fig.layout.annotations)
        else:
            assert tuple(fig.data[0].cells.values[1]) == ("4", "8", "12")
        formats = render_chart(fig, spec)
        assert set(formats) == {"png", "svg", "html"}
        png = inspect_bytes(formats["png"], "chart.png")
        svg = inspect_bytes(formats["svg"], "chart.svg")
        assert (png.width, png.height) == (1800, 1200)
        assert (svg.width, svg.height) == (1200, 800)
        for extension in ("svg", "html"):
            assert b"FIG." in formats[extension]
        for extension, content in formats.items():
            (previews / f"{spec['type']}.{extension}").write_bytes(content)


def test_legacy_charts_also_have_single_wordmark(repo):
    package = validate_input(repo, repo / "input" / "L001")
    for spec in chart_fixture():
        fig = build_figure(repo, spec, package)
        assert_single_wordmark(fig)


def test_schema_checks_type_specific_fields(repo, figures):
    package, (stack, scatter, heatmap, stats, table) = figures
    for spec, field in [(stack, "series"), (scatter, "y"), (heatmap, "z"),
                        (stats, "metrics"), (table, "columns")]:
        invalid = {**spec, "id": "fig_01"}
        del invalid[field]
        with pytest.raises(EditorialError):
            validate_chart_specs(repo, [invalid], package)
