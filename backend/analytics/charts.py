"""Bounded, deterministic data and specifications for chart renderers."""

import math

import numpy as np

from analytics.contracts import CorrelationRequest, GroupComparisonRequest, TrendRequest
from analytics.diagnostics import correlation, group_comparison, paired_values
from analytics.metrics import output, reject, require_numeric, warning
from analytics.selection import numeric_observations
from analytics.statistics import _quantile, column_warnings, counts
from analytics.temporal import trend


DERIVED = {
    "line": (TrendRequest, trend), "bar": (GroupComparisonRequest, group_comparison),
    "pie": (GroupComparisonRequest, group_comparison), "doughnut": (GroupComparisonRequest, group_comparison),
    "heatmap": (CorrelationRequest, correlation),
}


def chart(frame, selected, corrected, request):
    if request.chart_type in DERIVED:
        spec, calculate = DERIVED[request.chart_type]
        source = request.source
        if not isinstance(source, spec) or request.columns or request.units or request.point_limit or request.bins:
            reject("INVALID_CHART_CONFIG", "This chart requires the matching analytical source and no raw chart options.")
        scope = ("project_id", "dataset_id", "version_id", "filters")
        if any(getattr(source, field) != getattr(request, field) for field in scope):
            reject("INVALID_CHART_SCOPE", "The chart source must use the same dataset version and filters.")
        underlying = calculate(frame, selected, corrected, source)
        payload, issues = _derived(request.chart_type, underlying)
        columns, units, observations = (
            underlying["input_columns"], underlying["units"], underlying["observations"]
        )
        parameters = {"source_operation": source.operation, "source": underlying["parameters"],
                      "formula_id": underlying["formula_id"], "method_revision": underlying["method_version"]}
    else:
        payload, observations, issues = _raw(frame, selected, corrected, request)
        columns, units = request.columns, request.units
        parameters = {"bins": (request.bins or 10) if request.chart_type == "histogram" else None,
                      "point_limit": (request.point_limit or 500) if request.chart_type == "scatter" else None}
    payload.update(chart_type=request.chart_type, title=request.title, units=units,
                   limitations=[issue.message for issue in issues])
    return output("chart_" + request.chart_type, "chart_data", columns,
                  {"chart_type": request.chart_type, "title": request.title, **parameters},
                  {"chart": payload}, observations=observations, units=units, issues=issues,
                  available=bool(payload["data"]))


def _series(key, label, unit=None):
    return {"key": key, "label": label, "unit": unit}


def _derived(chart_type, source):
    values, units = source["values"], source["units"]
    issues = list(source["warnings"])
    unit = units.get("result")
    categories = []
    if chart_type == "line":
        x_label, y_label = "UTC period start", source["formula_id"]
        rows = values["periods"]
        categories = [{"key": row["start"], "label": row["start"]} for row in rows]
        data = [{"category": row["start"], "value": row["value"]} for row in rows]
    elif chart_type == "heatmap":
        x_label, y_label = "Column", "Column"
        categories = [{"key": name, "label": name} for name in values["columns"]]
        data = [
            {"x": x, "y": y, "value": values["matrix"][j][i]}
            for j, y in enumerate(values["columns"]) for i, x in enumerate(values["columns"])
        ]
        unit = "coefficient"
    else:
        x_label, y_label = "Group", source["formula_id"]
        rows = values["groups"]
        categories = [{
            "key": row["group_id"],
            "label": " / ".join(str(item["value"]) if item["value"] is not None else f"({item['kind']})"
                                for item in row["labels"]),
            "components": row["labels"],
        } for row in rows]
        data = [{"category": row["group_id"], "value": row["value"], "rank": row["rank"]} for row in rows]
        if chart_type in {"pie", "doughnut"} and (not values["contribution_denominator"] or not unit):
            issues.append(warning(
                "UNSUITABLE_PART_TO_WHOLE",
                "A part-to-whole chart requires a positive, complete, nonnegative additive total with a known unit.",
            ))
            data = []
    if source["status"] == "unavailable" or any(issue.code == "INCOMPATIBLE_UNITS" for issue in issues):
        data = []
    return {
        "axes": {"x": x_label, "y": y_label}, "series": [_series("value", source["formula_id"], unit)],
        "categories": categories, "data": data,
    }, issues


def _raw(frame, selected, corrected, request):
    kind, columns = request.chart_type, request.columns
    if request.source or len(columns) != (2 if kind == "scatter" else 1) or len(set(columns)) != len(columns):
        reject("INVALID_CHART_CONFIG", "Supply two distinct columns for scatter, or one column for histogram or box.")
    if (request.point_limit is not None and kind != "scatter") or (request.bins is not None and kind != "histogram"):
        reject("INVALID_CHART_CONFIG", "Only scatter accepts point limits and only histograms accept bins.")
    if request.units.keys() - set(columns):
        reject("INVALID_CHART_CONFIG", "Declare units only for chart columns.")
    require_numeric(frame, corrected, columns)
    if kind == "scatter":
        return _scatter(selected, columns, request)
    name = columns[0]
    numbers, missing = numeric_observations(selected[name])
    count = counts(len(selected), len(numbers), missing)
    issues = column_warnings(count, name)
    chart_unit = request.units.get(name)
    if kind == "histogram":
        data = _histogram(numbers, request.bins or 10) if len(numbers) else []
        if data and len(data) < (request.bins or 10):
            issues.append(warning("HISTOGRAM_BINS_REDUCED", "Constant data or indistinguishable boundaries reduced the requested bin count."))
        payload = {"axes": {"x": name, "y": "Count"}, "series": [_series("count", "Observations", "observations")],
                   "binning": "Equal-width where representable. The final interval includes its upper bound.",
                   "data": data}
    else:
        ordered = np.sort(numbers.to_numpy())
        stats = dict(zip(("minimum", "q1", "median", "q3", "maximum"),
                         (_quantile(ordered, p) for p in (0, 25, 50, 75, 100)), strict=True)) if len(numbers) else None
        payload = {"axes": {"x": "Column", "y": name},
                   "series": [_series(field, field, chart_unit) for field in ("minimum", "q1", "median", "q3", "maximum")],
                   "whiskers": "Observed minimum and maximum", "data": [{"category": name, **stats}] if stats else []}
    return {**payload, "categories": [{"key": name, "label": name}]}, {name: count}, issues


def _scatter(selected, columns, request):
    x, y, count = paired_values(selected, *columns)
    point_limit = request.point_limit or 500
    visible = min(len(x), point_limit)
    indexes = (
        [step * (len(x) - 1) // (visible - 1) for step in range(visible)] if visible > 1 else list(range(visible))
    )
    issues = column_warnings(count, None)
    if visible < len(x):
        issues.append(warning("CHART_SAMPLED", "Evenly spaced row positions are shown. Observation counts use all valid pairs."))
    data = [
        {"x": float(x.iloc[index]), "y": float(y.iloc[index]), "row_position": int(x.index[index])}
        for index in indexes
    ]
    return {
        "axes": {"x": columns[0], "y": columns[1]}, "categories": [], "data": data,
        "series": [_series(key, column, request.units.get(column)) for key, column in zip(("x", "y"), columns, strict=True)],
        "sampling": {"method": "evenly_spaced_by_version_order", "valid_pairs": len(x), "points": visible},
    }, {"pairs": count}, issues


def _histogram(numbers, bins):
    lower, upper = float(numbers.min()), float(numbers.max())
    if lower == upper:
        return [{"lower": lower, "upper": upper, "count": len(numbers)}]
    edges = sorted({
        math.fsum((lower * (1 - index / bins), upper * (index / bins))) for index in range(bins + 1)
    })
    indexes = np.clip(np.searchsorted(edges, numbers.to_numpy(), side="right") - 1, 0, len(edges) - 2)
    frequencies = np.bincount(indexes, minlength=len(edges) - 1)
    return [
        {"lower": left, "upper": right, "count": int(total)}
        for left, right, total in zip(edges[:-1], edges[1:], frequencies, strict=True)
    ]
