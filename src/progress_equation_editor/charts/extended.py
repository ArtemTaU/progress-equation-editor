"""Additional figure types backed directly by approved research data."""

from __future__ import annotations

from html import escape
import textwrap

from plotly.colors import sample_colorscale

from ..covers.compose import font
from ..validation.files import EditorialError
from .data import coordinate_key, number, read_columns


def _category(value):
    if value is None or not str(value).strip():
        raise EditorialError("Chart categories need a nonempty value")
    return str(value)


def show_scatter(fig, spec, data, theme):
    x, y = spec["x"]["column"], spec["y"]["column"]
    if x == y:
        raise EditorialError("Scatter requires different x and y columns")
    pairs = [(number(a), number(b)) for a, b in read_columns(data, [x, y])
             if a not in (None, "") and b not in (None, "")]
    if not pairs:
        raise EditorialError("Scatter needs at least one complete numeric pair")
    x_values, y_values = zip(*pairs)
    fig.add_scatter(x=x_values, y=y_values, mode="markers",
                    marker={"color": theme["colors"]["primary"], "size": 16})


def show_stack(fig, spec, data, theme):
    categories = spec["category_order"]
    series = spec["series"]
    columns = [spec["y"]["column"], *(entry["column"] for entry in series)]
    if len(set(columns)) != len(columns) or len({entry["label"] for entry in series}) != len(series):
        raise EditorialError("Stack columns and series labels must be distinct")
    rows = {}
    for category, *values in read_columns(data, columns):
        category = _category(category)
        if category in rows:
            raise EditorialError("Expected one approved row per stacked category")
        rows[category] = values
    if set(categories) != rows.keys():
        raise EditorialError("Stack category_order must enumerate every actual category")
    colors = theme["colors"]
    patterns = ("", "/", "\\", "x", "-", "|", ".")
    for index, (entry, pattern) in enumerate(zip(series, patterns)):
        fig.add_bar(
            x=[number(rows[category][index]) for category in categories],
            y=list(map(escape, categories)), orientation="h", name=escape(entry["label"]),
            marker={"color": colors["primary"] if index % 2 == 0 else colors["highlight"],
                    "pattern": {"shape": pattern}},
        )
    fig.update_layout(barmode="relative", showlegend=True,
                      legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"})
    fig.update_yaxes(type="category", categoryorder="array",
                     categoryarray=list(map(escape, categories)), autorange="reversed")
    fig.update_xaxes(rangemode="tozero")


def show_heatmap(fig, spec, data, theme):
    columns = [spec[axis]["column"] for axis in ("x", "y", "z")]
    if len(set(columns)) != 3:
        raise EditorialError("Heatmap needs three distinct columns")
    cells = {}
    for raw_x, raw_y, raw_z in read_columns(data, columns):
        key = _category(raw_x), _category(raw_y)
        if key in cells:
            raise EditorialError("Heatmap requires one approved value for each coordinate pair")
        cells[key] = None if raw_z in (None, "") else number(raw_z)
    observed = [(key, value) for key, value in cells.items() if value is not None]
    if not observed:
        raise EditorialError("Heatmap needs a measured cell")
    x_labels = list(dict.fromkeys(x for x, _ in cells))
    y_labels = list(dict.fromkeys(y for _, y in cells))
    x_index = {value: index for index, value in enumerate(x_labels)}
    y_index = {value: index for index, value in enumerate(y_labels)}
    values = [value for _, value in observed]
    low, high = min(values), max(values)
    colors = theme["colors"]
    scale = [[0, colors["grid"]], [1, colors["primary"]]]
    fractions = [(value - low) / (high - low) if low != high else 1 for value in values]
    fills = sample_colorscale(scale, fractions)
    xs, ys, hover, shapes = [], [], [], []
    for ((x_label, y_label), value), fill in zip(observed, fills):
        x, y = x_index[x_label], y_index[y_label]
        # SVG rectangles keep the exported chart vector-only.
        shapes.append({
            "type": "rect", "x0": x - 0.5, "x1": x + 0.5, "y0": y - 0.5, "y1": y + 0.5,
            "layer": "below", "fillcolor": fill, "line": {"color": colors["grid"], "width": 1},
        })
        xs.append(x)
        ys.append(y)
        hover.append(f"{escape(x_label)} · {escape(y_label)}<br>{value:g} {escape(spec['z']['unit'])}")
    fig.update_layout(shapes=shapes)
    colorbar = {
        "title": {"text": escape(f"{spec['z']['label']} · {spec['z']['unit']}"), "side": "right"},
        "x": 1.0, "xanchor": "left", "thickness": 14, "xpad": 4,
        "nticks": 4, "tickfont": {"size": theme["fonts"]["footer"]},
    }
    if low == high:
        colorbar.update(tickmode="array", tickvals=[low])
        scale = [[0, colors["primary"]], [1, colors["primary"]]]
    show_labels = len(x_labels) <= 5 and len(y_labels) <= 5
    fig.add_scatter(x=xs, y=ys, mode="markers+text" if show_labels else "markers",
                    text=[coordinate_key(value) for value in values] if show_labels else None,
                    textposition="middle center",
                    textfont={"size": theme["fonts"]["axis"],
                              "color": [colors["background"] if fraction >= 0.6 else colors["text"]
                                        for fraction in fractions]},
                    hovertext=hover, hoverinfo="text",
                    marker={"color": values, "colorscale": scale, "showscale": True,
                            "opacity": 0.01, "colorbar": colorbar})
    for labels, update in ((x_labels, fig.update_xaxes), (y_labels, fig.update_yaxes)):
        update(tickmode="array", tickvals=list(range(len(labels))),
               ticktext=list(map(escape, labels)), range=[-0.5, len(labels) - 0.5], showgrid=False)


def show_stats(fig, spec, data, theme):
    metrics = spec["metrics"]
    columns = [metrics["label_column"], metrics["value_column"]]
    if "unit_column" in metrics:
        columns.append(metrics["unit_column"])
    if len(set(columns)) != len(columns):
        raise EditorialError("Metric columns must be distinct")
    rows = read_columns(data, columns)
    if len(rows) > 6:
        raise EditorialError("A Stats figure can display up to six approved metrics")
    colors, fonts = theme["colors"], theme["fonts"]
    column_count = min(len(rows), 3)
    row_count = (len(rows) + column_count - 1) // column_count
    for index, (raw_label, raw_value, *unit) in enumerate(rows):
        value = _category(raw_value)
        label = _category(raw_label)
        unit_text = str(unit[0]) if unit and unit[0] is not None else ""
        display = f"{value} {unit_text}".strip()
        label_lines = textwrap.wrap(label, width=15, break_long_words=False, break_on_hyphens=False)
        if len(label_lines) > 2 or any(len(line) > 18 for line in label_lines) or len(display) > 13:
            raise EditorialError("Shorten the approved metric labels or formatted values to fit the Stats figure")
        row, column = divmod(index, column_count)
        x, y = (column + 0.5) / column_count, 1 - (row + 0.5) / row_count
        fig.add_shape(type="rect", xref="paper", yref="paper", layer="below",
                      x0=x - 0.46 / column_count, x1=x + 0.46 / column_count,
                      y0=y - 0.39 / row_count, y1=y + 0.39 / row_count,
                      fillcolor=colors["grid"], line={"width": 0})
        fig.add_annotation(
            x=x, y=y + 0.13 / row_count, xref="paper", yref="paper", showarrow=False,
            xanchor="center", yanchor="middle",
            text=f"<b>{escape(display)}</b>", font={"size": fonts["title"], "color": colors["text"]},
        )
        fig.add_annotation(
            x=x, y=y - 0.16 / row_count, xref="paper", yref="paper", showarrow=False,
            xanchor="center", yanchor="middle", align="center",
            text="<br>".join(map(escape, label_lines)),
            font={"size": fonts["axis"], "color": colors["text"]},
        )

def show_table(fig, spec, data, theme):
    columns = spec["columns"]
    names = [entry["column"] for entry in columns]
    if len(set(names)) != len(names):
        raise EditorialError("Table columns must be distinct")
    colors, fonts = theme["colors"], theme["fonts"]
    rows = read_columns(data, names)
    headings = [f"{entry['label']} · {entry['unit']}" if "unit" in entry else entry["label"]
                for entry in columns]
    cell_values = [tuple("" if item is None else str(item) for item in row) for row in rows]
    vertical = fig.layout.height - fig.layout.margin.t - fig.layout.margin.b
    row_height = fonts["axis"] + 9
    available_width = fig.layout.width - fig.layout.margin.l - fig.layout.margin.r
    face = font(fonts["primary"], fonts["fallback"], fonts["axis"])
    weights = [max(face.getlength(value) for value in (heading, *values)) + 28
               for heading, values in zip(headings, zip(*cell_values))]
    if (len(rows) + 1) * row_height > vertical or sum(weights) > available_width:
        raise EditorialError("The approved table needs to be split or narrowed to fit the figure")
    fig.add_table(
        columnwidth=weights,
        header={"values": list(map(escape, headings)), "fill_color": colors["grid"], "height": row_height},
        cells={"values": [list(map(escape, values)) for values in zip(*cell_values)],
               "fill_color": colors["background"], "line_color": colors["grid"], "height": row_height},
    )


RENDERERS = {
    "scatter": show_scatter, "horizontal_stacked_bar": show_stack, "heatmap": show_heatmap,
    "stats": show_stats, "table": show_table,
}
