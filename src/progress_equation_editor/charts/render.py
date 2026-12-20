"""Shared Plotly theme, scientific figures and offline exports."""

from __future__ import annotations

from functools import lru_cache
from html import escape
import math
from pathlib import Path
import re
import textwrap

import plotly.graph_objects as go
from plotly.offline import get_plotlyjs

from ..validation.contracts import ResearchPackage
from ..validation.files import EditorialError, read_yaml
from ..validation.images import inspect_bytes
from .data import coordinate_key, histogram, series
from .extended import RENDERERS
from .static import export_static


def _text(value: str) -> str:
    # Disable MathJax delimiter discovery and prevent user text from becoming markup.
    return escape(value).replace("$", "&#36;")


def _line_breaks(value: str, width: int) -> list[str]:
    return textwrap.wrap(" ".join(value.split()), width, break_long_words=False, break_on_hyphens=False)


def _axis_label(axis: dict) -> str:
    return _text(f"{axis['label']} · {axis['unit']}")


def build_figure(repository: Path, spec: dict, research: ResearchPackage) -> go.Figure:
    theme = read_yaml(repository / "standards" / "chart_theme.yaml")
    data = research.files.get(f"data/{spec['data']}")
    if data is None:
        raise EditorialError("No approved data for the required chart")
    c = theme["colors"]
    f = theme["fonts"]
    family = f"{f['primary']}, {f['fallback']}"
    fig = go.Figure()
    fig.update_layout(
        template="none",
        meta={"png_scale": theme["png_scale"]},
        width=theme["width"],
        height=theme["height"],
        margin=theme["margin"],
        paper_bgcolor=c["background"],
        plot_bgcolor=c["background"],
        font={"family": family, "color": c["text"], "size": f["axis"]},
        showlegend=False,
        bargap=0.28,
    )
    axis = {
        "showgrid": False,
        "zeroline": False,
        "showline": True,
        "linecolor": c["grid"],
        "automargin": True,
        "nticks": theme["mobile"]["max_ticks"],
        "tickangle": 0,
        "ticklabeloverflow": "hide past div",
        "tickfont": {"size": f["axis"], "color": c["muted"]},
    }
    if "x" in spec:
        standoff = theme["axis_title_standoff"]
        fig.update_xaxes(**axis, title={"text": _axis_label(spec["x"]), "standoff": standoff})
        fig.update_yaxes(**axis, gridcolor=c["grid"], gridwidth=theme["grid_width"],
                         title={"text": _axis_label(spec["y"]), "standoff": standoff})
        fig.update_yaxes(showgrid=True)
    else:
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)

    def label(text, x, y, size, color, *, bold=False, align="left"):
        fig.add_annotation(
            x=x, y=y, xref="paper", yref="paper", xanchor=align, yanchor="top",
            text=f"<b>{text}</b>" if bold else text, showarrow=False, align=align,
            font={"size": size, "color": color, "family": family},
        )

    title = _line_breaks(spec["title"], 35)
    subtitle = _line_breaks(spec["subtitle"], 57)
    if len(title) > 2 or len(subtitle) > 2 or any(len(line) > 43 for line in title):
        raise EditorialError("Chart title or subtitle exceeds the readable canvas")
    title_start = 67
    subtitle_start = title_start + (f["title"] + 9) * len(title)
    top_margin = max(theme["margin"]["t"], subtitle_start + (f["subtitle"] + 6) * len(subtitle) + 22)
    if spec["type"] == "horizontal_stacked_bar":
        top_margin += f["axis"] + 12
    fig.update_layout(margin_t=top_margin)

    horizontal = theme["width"] - theme["margin"]["l"] - theme["margin"]["r"]
    actual_vertical = theme["height"] - top_margin - theme["margin"]["b"]
    left = (52 - theme["margin"]["l"]) / horizontal
    right = (theme["width"] - 55 - theme["margin"]["l"]) / horizontal

    def paper_y(pixels):
        return 1 + (top_margin - pixels) / actual_vertical

    label(" ".join(theme["wordmark"]), left, paper_y(18), f["brand"], c["muted"])
    label("<br>".join(map(_text, title)), left, paper_y(title_start), f["title"], c["text"], bold=True)
    label("<br>".join(map(_text, subtitle)), left, paper_y(subtitle_start), f["subtitle"], c["muted"])
    citations = "; ".join(research.sources[source].citation for source in spec["source_ids"])
    footer = _line_breaks(f"Source: {citations}", 47)
    if len(footer) > 2 or any(len(line) > 55 for line in footer):
        footer = _line_breaks("Source: See article references", 47)
    footer_y = paper_y(theme["height"] - 93)
    label("<br>".join(map(_text, footer)), left, footer_y, f["footer"], c["muted"])
    label(f"FIG. {spec['id'][4:]}", right, footer_y, f["footer"], c["muted"], align="right")

    if spec["type"] in RENDERERS:
        RENDERERS[spec["type"]](fig, spec, data, theme)
        return fig

    if spec["type"] == "histogram":
        edges, heights, counts, midpoint = histogram(spec, data)
        widths = [right_edge - left_edge for left_edge, right_edge in zip(edges, edges[1:])]
        centers = [left_edge + width / 2 for left_edge, width in zip(edges, widths)]
        fig.add_bar(
            x=centers, y=heights, width=[width * 0.94 for width in widths],
            marker={"color": c["primary"], "opacity": 0.76},
            customdata=list(zip(edges, edges[1:], counts)),
            hovertemplate="[%{customdata[0]}, %{customdata[1]}] · %{y}<br>Count: %{customdata[2]}<extra></extra>",
        )
        fig.update_xaxes(range=[edges[0], edges[-1]])
        fig.update_yaxes(rangemode="tozero")
        for annotation in spec["annotations"]:
            fig.add_vline(x=midpoint, line={"color": c["highlight"], "dash": "dash", "width": 4})
            fig.add_annotation(x=midpoint, xref="x", y=0.98, yref="paper", xshift=12,
                               xanchor="left" if midpoint <= centers[len(centers) // 2] else "right",
                               text=_text(annotation["label"]), showarrow=False,
                               font={"color": c["highlight"], "size": f["axis"]})
        return fig

    x, y = series(spec, data)
    log = spec.get("y_scale") == "log"
    points = {coordinate_key(value): (value, height) for value, height in zip(x, y)}
    if spec["type"] == "line":
        fill = spec.get("fill", False)
        if log and (fill or any(value is not None and value <= 0 for value in y)):
            raise EditorialError("Log chart requires positive values and no baseline fill")
        if fill and (None in y or any(value < 0 for value in y)):
            raise EditorialError("Line fill is unsupported across missing values or below zero")
        channel = tuple(int(c["primary"][offset:offset + 2], 16) for offset in (1, 3, 5))
        fig.add_scatter(
            x=x, y=y, mode="lines" if sum(value is not None for value in y) > 1 else "markers",
            connectgaps=False, line={"color": c["primary"], "width": theme["line_width"]},
            marker={"color": c["primary"]},
            fill="tozeroy" if fill else None, fillcolor=f"rgba{(*channel, theme['fill_opacity'])}",
        )
        if fill:
            fig.update_yaxes(rangemode="tozero")
        if log:
            fig.update_yaxes(type="log", title_text=f"{_axis_label(spec['y'])} (log scale)")
    else:
        highlights = {annotation["x"] for annotation in spec["annotations"] if annotation["type"] == "highlight"}
        fig.add_bar(
            x=x, y=y,
            marker_color=[c["highlight"] if value in highlights else c["primary"] for value in x],
            marker_pattern_shape=["/" if value in highlights else "" for value in x],
            opacity=0.82,
        )
        fig.update_xaxes(type="category", categoryorder="array", categoryarray=x)
        fig.update_yaxes(rangemode="tozero")

    for annotation in spec["annotations"]:
        point = points.get(annotation["x"])
        if point is None or point[1] is None:
            raise EditorialError("Chart annotation must refer to an actual observation")
        value, height = point
        is_line = spec["type"] == "line"
        if is_line:
            fig.add_scatter(x=[value], y=[height], mode="markers", marker={"color": c["primary"], "size": 14},
                            hoverinfo="skip", showlegend=False)
        label_offset = f["axis"] + theme["line_width"] if is_line else 15
        fig.add_annotation(
            x=value, y=height if not log else math.log10(height),
            text=_text(annotation["label"]), showarrow=False,
            yshift=label_offset if height >= 0 else -label_offset,
            xanchor="right" if value == x[-1] and is_line else "center",
            font={"color": c["highlight"] if annotation["type"] == "highlight" else c["primary"],
                  "size": f["axis"]},
        )
    return fig


@lru_cache(maxsize=1)
def _offline_plotly() -> str:
    # Drop literal image payloads for unused UI in the upstream local bundle.
    pattern = r"data:image/[a-z+.-]+(?:;[a-z0-9=+.-]+)*,[^\s\"'<>]{8,}"
    return re.sub(pattern, "", get_plotlyjs(), flags=re.IGNORECASE)


def _html(fig: go.Figure, spec: dict) -> bytes:
    # Plotly serializes authored data separately from its local JavaScript.
    plot = fig.to_html(
        full_html=False, include_plotlyjs=False, include_mathjax=False,
        div_id=spec["id"], config={"displaylogo": False, "responsive": True,
                                  "modeBarButtonsToRemove": ["toImage"]},
    )
    width, height = fig.layout.width, fig.layout.height
    content = f"""<!doctype html>
<html lang="en-US"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' file: blob:">
<title>{escape(spec["title"])}</title>
<style>body{{margin:0;background:#101A29;color:#F1F5F9;font:1rem sans-serif}}figure{{margin:0;overflow:auto}}figcaption{{padding:1em}}.chart-frame{{position:relative;width:100%;max-width:{width}px;aspect-ratio:{width}/{height};overflow:hidden}}.chart-canvas{{position:absolute;inset:0 auto auto 0;width:{width}px;transform-origin:top left}}</style>
<script>{_offline_plotly()}</script>
</head><body><main><figure aria-label="{escape(spec["alt_text"], quote=True)}">
<div class="chart-frame"><div class="chart-canvas">{plot}</div></div>
<script>
  const frame = document.querySelector(".chart-frame");
  const canvas = frame.firstElementChild;
  const fit = () => canvas.style.transform = "scale(" + frame.clientWidth / {width} + ")";
  new ResizeObserver(fit).observe(frame);
  fit();
</script>
<figcaption>FIG. {spec["id"][4:]}. {escape(spec["caption"])}</figcaption>
</figure></main></body></html>
"""
    return content.encode("utf-8")


def render_chart(fig: go.Figure, spec: dict) -> dict[str, bytes]:
    """Return all formats only after each format has passed technical checks."""
    width, height = fig.layout.width, fig.layout.height
    result = export_static(fig.to_json(), width, height, png_scale=fig.layout.meta["png_scale"])
    html = _html(fig, spec)
    inspect_bytes(html, f"{spec['id']}.html")
    result["html"] = html
    return result
