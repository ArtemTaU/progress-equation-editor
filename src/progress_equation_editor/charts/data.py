"""Load approved chart columns and execute the specified V1 transforms."""

from __future__ import annotations

from bisect import bisect_right
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
import math
from pathlib import Path
import re
from statistics import median

from ..validation.files import EditorialError

DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def read_columns(path: Path, columns: list[str]) -> list[tuple]:
    columns = list(dict.fromkeys(columns))
    rows = []
    try:
        if path.suffix.lower() == ".parquet":
            import pyarrow.parquet as parquet

            file = parquet.ParquetFile(path, pre_buffer=False)
            names = file.schema_arrow.names
            if len(names) != len(set(names)) or not set(columns) <= set(names):
                raise EditorialError("Approved data has ambiguous or missing columns")
            table = file.read(columns=columns, use_threads=False)
            rows = [tuple(row[column] for column in columns) for row in table.to_pylist()]
        else:
            with path.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.reader(stream, strict=True)
                header = next(reader, [])
                if len(header) != len(set(header)) or not set(columns) <= set(header):
                    raise EditorialError("Approved data has ambiguous or missing columns")
                positions = [header.index(column) for column in columns]
                for row in reader:
                    if len(row) != len(header):
                        raise EditorialError("CSV row length differs from its header")
                    rows.append(tuple(row[index] for index in positions))
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        if isinstance(exc, EditorialError):
            raise
        raise EditorialError("Cannot load approved chart columns") from None
    if not rows:
        raise EditorialError("Approved chart data contains no observations")
    return rows


def number(value) -> float:
    if isinstance(value, bool):
        raise EditorialError("Boolean data cannot be plotted as a number")
    if isinstance(value, str):
        value = value.strip()
        if not DECIMAL.fullmatch(value):
            raise EditorialError("Chart data contains a nonnumeric value")
    elif not isinstance(value, (int, float, Decimal)):
        raise EditorialError("Chart data contains a nonnumeric value")
    try:
        result = float(value)
    except (ValueError, OverflowError):
        raise EditorialError("Chart data contains an invalid number") from None
    if not math.isfinite(result):
        raise EditorialError("Chart data contains nonfinite numbers")
    return result


def _time(value):
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    if isinstance(value, str) and not DECIMAL.fullmatch(value.strip()):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            raise EditorialError("Line x values must be numeric or ISO dates/times") from None
    return number(value)


def coordinate_key(value) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, datetime):
        if value.time() == datetime.min.time() and value.tzinfo is None:
            return value.date().isoformat()
        return value.isoformat()
    return str(value)


def series(spec: dict, data: Path) -> tuple[list, list]:
    rows = read_columns(data, [spec["x"]["column"], spec["y"]["column"]])
    if spec["x"]["column"] == spec["y"]["column"]:
        raise EditorialError("Choose distinct columns for x and y")
    x, y = zip(*rows)
    if any(v is None or (isinstance(v, str) and not v.strip()) for v in x):
        raise EditorialError("Every observation needs an x coordinate")
    values = [None if v in (None, "") else number(v) for v in y]
    if all(v is None for v in values):
        raise EditorialError("Approved data has no measured y values")
    if spec["type"] == "line":
        x = [_time(v) for v in x]
        kinds = {type(v) for v in x}
        if len(kinds) > 1:
            raise EditorialError("Line x values must have one consistent type")
        if isinstance(x[0], datetime):
            timezone_kinds = {v.tzinfo is not None for v in x}
            if len(timezone_kinds) > 1:
                raise EditorialError("Line x timestamps cannot mix local time with offset time")
            if True in timezone_kinds:
                x = [v.astimezone(timezone.utc) for v in x]
        pairs = sorted(zip(x, values), key=lambda pair: pair[0])
    else:
        x = [str(v) for v in x]
        if set(x) != set(spec["category_order"]):
            raise EditorialError("Bar category_order must enumerate every actual category")
        ordered = dict(zip(x, values))
        pairs = [(category, ordered[category]) for category in spec["category_order"]]
    if len(set(x)) != len(x):
        raise EditorialError("Duplicate x values require disambiguated Research data")

    x, y = map(list, zip(*pairs))
    transform = spec.get("transform", "none")
    if transform != "none":
        baseline = next((v for key, v in zip(x, y) if coordinate_key(key) == transform["base_x"]), None)
        if baseline is None or baseline == 0:
            raise EditorialError("Index base must identify one nonzero measured observation")
        y = [None if value is None else number(100 * (value / baseline)) for value in y]
    return x, y


def histogram(spec: dict, data: Path) -> tuple[list[float], list[float], list[int], float]:
    values = [number(row[0]) for row in read_columns(data, [spec["x"]["column"]])]
    if "bin_edges" in spec:
        edges = [number(value) for value in spec["bin_edges"]]
    else:
        low, high = min(values), max(values)
        if high == low:
            raise EditorialError("Constant data requires approved explicit histogram edges")
        step = number((high - low) / spec["bin_count"])
        edges = [low + step * index for index in range(spec["bin_count"])] + [high]
    widths = [number(right - left) for left, right in zip(edges, edges[1:])]
    if any(width <= 0 for width in widths):
        raise EditorialError("Histogram edges must increase strictly")
    if min(values) < edges[0] or max(values) > edges[-1]:
        raise EditorialError("Approved histogram edges must cover all observations")
    counts = [0] * len(widths)
    for value in values:
        index = min(bisect_right(edges, value) - 1, len(counts) - 1)
        counts[index] += 1
    measure = spec["y"]["measure"]
    if measure == "percent":
        heights = [100 * count / len(values) for count in counts]
    elif measure == "density":
        heights = [number(count / len(values) / width) for count, width in zip(counts, widths)]
    else:
        heights = counts.copy()
    return edges, heights, counts, median(values)
