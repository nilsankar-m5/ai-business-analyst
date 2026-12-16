"""Pairwise correlation, grouped metrics and potential outlier detection."""

from itertools import combinations
import math

import numpy as np
import pandas as pd

from analytics.calendar import bucket_dates, dates_utc
from analytics.metrics import MetricPlan, aligned_units, numeric_aggregate, output, reject, require_numeric, typed_key, warning
from analytics.selection import numeric_observations, require_columns
from analytics.statistics import _quantile, column_warnings, counts, finite, stable_sum
from services.data_quality import iqr_fences
from services.dataset_profiling import NUMERIC_ROLES, inspect_column, json_value, missing_mask


MAX_GROUPS = 100


def paired_values(frame, left, right):
    x, _ = numeric_observations(frame[left])
    y, _ = numeric_observations(frame[right])
    common = x.index.intersection(y.index, sort=False)
    missing = int((missing_mask(frame[left]) | missing_mask(frame[right])).sum())
    return x.loc[common], y.loc[common], counts(len(frame), len(common), missing)


def _centered(numbers):
    """Scale deviations before multiplication to keep correlation and Z-scores finite."""
    low, high = float(numbers.min()), float(numbers.max())
    center = low / 2 + high / 2
    scale = max(abs(low - center), abs(high - center))
    if scale == 0:
        return np.zeros(len(numbers))
    scaled = (numbers.to_numpy() - center) / scale
    return scaled - math.fsum(scaled) / len(numbers)


def _association(x, y, method):
    # Constant inputs are checked before ranking.
    if len(x) < 3:
        return None, "INSUFFICIENT_PAIRS"
    if x.min() == x.max() or y.min() == y.max():
        return None, "CONSTANT_COLUMN"
    if method == "spearman":
        x, y = x.rank(method="average"), y.rank(method="average")
    a, b = _centered(x), _centered(y)
    denominator = math.sqrt(float(np.dot(a, a)) * float(np.dot(b, b)))
    if denominator == 0:
        return None, "CONSTANT_COLUMN"
    value = max(-1.0, min(1.0, float(np.dot(a, b)) / denominator))
    return (0.0 if abs(value) < 1e-15 else value), None


def _strength(coefficient):
    magnitude = abs(coefficient)
    return (
        "none" if magnitude == 0 else "weak" if magnitude < 0.3 else
        "moderate" if magnitude < 0.7 else "strong"
    )


def correlation(frame, selected, corrected, request):
    columns = request.columns
    if len(set(columns)) != len(columns):
        reject("DUPLICATE_ANALYTICAL_COLUMN", "Correlation requires unique column selections.")
    require_numeric(frame, corrected, columns)
    summaries = {}
    for name in columns:
        values, _ = numeric_observations(selected[name])
        summaries[name] = (values, missing_mask(selected[name]))
    pairs, observations, issues = [], {}, []
    matrix = [[None] * len(columns) for _ in columns]
    for index, name in enumerate(columns):
        values = summaries[name][0]
        matrix[index][index] = 1.0 if len(values) >= 3 and values.min() != values.max() else None
    for i, j in combinations(range(len(columns)), 2):
        x_name, y_name = columns[i], columns[j]
        x, x_missing = summaries[x_name]
        y, y_missing = summaries[y_name]
        shared = x.index.intersection(y.index, sort=False)
        sample = counts(len(selected), len(shared), int((x_missing | y_missing).sum()))
        coefficient, reason = _association(x.loc[shared], y.loc[shared], request.method)
        matrix[i][j] = matrix[j][i] = coefficient
        observations[f"pair_{i}_{j}"] = sample
        pairs.append({
            "x": x_name, "y": y_name, "coefficient": coefficient, "warning": reason,
            "direction": None if coefficient is None else (
                "positive" if coefficient > 0 else "negative" if coefficient < 0 else "none"
            ),
            "strength": _strength(coefficient) if coefficient is not None else None,
            "observations": sample.model_dump(),
        })
    if any(pair["warning"] for pair in pairs):
        issues.append(warning("CORRELATION_UNAVAILABLE", "At least one pair has fewer than three valid observations or a constant input."))
    if any(count.excluded for count in observations.values()):
        issues.append(warning("PAIRWISE_EXCLUSIONS", "Pairs exclude rows that are missing or invalid in either input."))
    return output(request.method, "pairwise_complete_" + request.method, columns,
                  {"method": request.method, "minimum_paired_observations": 3},
                  {"columns": columns, "pairs": pairs, "matrix": matrix, "limitations": [
                      "Descriptive association only. Pair samples may differ. No significance test was applied.",
                  ]}, observations=observations, issues=issues,
                  available=any(pair["coefficient"] is not None for pair in pairs))


def _group_labels(frame, selected, key, corrected):
    column = selected[key.column]
    missing = missing_mask(column)
    if key.grain:
        periods = bucket_dates(dates_utc(column), key.grain)
        keys = [("date", value.start_time.date().isoformat()) if not pd.isna(value) else (
            ("missing", None) if absent else ("invalid", None)
        ) for value, absent in zip(periods, missing, strict=True)]
    else:
        _, _, kinds, _, _, _, role, _ = inspect_column(frame[key.column])
        role = corrected.get(key.column, role)
        if role in NUMERIC_ROLES and "number" in kinds:
            reject("INVALID_GROUP_COLUMN", "Select a categorical grouping column or confirm its categorical role.")
        keys = [
            ("missing", None) if absent else typed_key(value) or ("invalid", None)
            for value, absent in zip(column, missing, strict=True)
        ]
    return keys


def group_comparison(frame, selected, corrected, request):
    names = [key.column for key in request.groups]
    if len(set(names)) != len(names):
        reject("DUPLICATE_ANALYTICAL_COLUMN", "Each grouping column must be unique.")
    require_columns(frame, names)
    keys = [_group_labels(frame, selected, key, corrected) for key in request.groups]
    positions = {}
    has_missing = has_invalid = False
    for index, label in zip(selected.index, zip(*keys, strict=True), strict=True):
        positions.setdefault(label, []).append(index)
        if len(positions) > MAX_GROUPS:
            reject("ANALYTICAL_GROUP_LIMIT", "The selection has more than 100 distinct groups.")
        has_missing |= any(kind == "missing" for kind, _ in label)
        has_invalid |= any(kind == "invalid" for kind, _ in label)
    plan = MetricPlan(request.metric, frame, corrected)
    rows, measurements, issues = [], [], []
    for number, (labels, indexes) in enumerate(positions.items(), 1):
        metric = plan.measure(selected.loc[indexes])
        measurements.append(metric)
        rows.append({
            "group_id": number, "labels": [
                {"column": key.column, "kind": kind, "value": json_value(value, max_text=256),
                 "label_truncated": isinstance(value, str) and len(value) > 256}
                for key, (kind, value) in zip(request.groups, labels, strict=True)
            ],
            "row_count": len(indexes), **metric.record(), "rank": None, "contribution_percentage": None,
        })
    usable = [row for row in rows if row["value"] is not None]
    compatible = aligned_units(measurements) and not any(
        item.code == "INCOMPATIBLE_UNITS" for measurement in measurements for item in measurement.warnings
    )
    if has_missing:
        issues.append(warning("MISSING_GROUP_LABEL", "Missing labels are included as their own group."))
    if has_invalid:
        issues.append(warning("INVALID_GROUP_LABEL", "Invalid labels are included as their own group."))
    if any(row["row_count"] < 3 for row in rows):
        issues.append(warning("SMALL_GROUP", "At least one group has fewer than three rows."))
    if not compatible:
        issues.append(warning("INCOMPATIBLE_UNITS", "Ranking and contribution require compatible units."))
    if len(usable) != len(rows):
        issues.append(warning("UNAVAILABLE_GROUP", "Some groups have unavailable metrics."))
    if any(row["warnings"] for row in usable):
        issues.append(warning("PARTIAL_GROUP", "Some group metrics exclude invalid or missing inputs."))
    if compatible:
        ranks = {value: i for i, value in enumerate(sorted({row["value"] for row in usable}, reverse=True), 1)}
        for row in usable:
            row["rank"] = ranks[row["value"]]
    contribution_base = None
    if compatible and plan.additive and usable and len(usable) == len(rows) and all(row["value"] >= 0 for row in usable):
        contribution_base = stable_sum(row["value"] for row in usable)
        if contribution_base:
            for row in usable:
                row["contribution_percentage"] = 100 * (row["value"] / contribution_base)
        else:
            issues.append(warning("CONTRIBUTION_UNAVAILABLE", "Contribution requires a positive finite total."))
    return output(plan.formula, plan.method, [*names, *plan.columns], {
        "groups": [key.model_dump() for key in request.groups], "metric": plan.parameters(), "rank_method": "dense_descending",
        "timezone": "UTC",
    }, {"groups": rows, "contribution_denominator": contribution_base},
        units=usable[0]["units"] if compatible and usable else {}, issues=issues, available=bool(usable))


def outliers(frame, selected, corrected, request):
    require_numeric(frame, corrected, [request.column])
    series = selected[request.column]
    numbers, missing = numeric_observations(series)
    observed = counts(len(series), len(numbers), missing)
    issues = column_warnings(observed, request.column)
    threshold = request.threshold if request.threshold is not None else (1.5 if request.method == "iqr" else 3.0)
    minimum = 4 if request.method == "iqr" else 3
    lower = upper = None
    flagged = None
    if len(numbers) < minimum:
        issues.append(warning("INSUFFICIENT_OUTLIER_SAMPLE", f"This method requires {minimum} valid observations."))
    elif request.method == "iqr":
        ordered = np.sort(numbers.to_numpy())
        q1, q3 = (_quantile(ordered, value) for value in (25, 75))
        spread, lower_fence, upper_fence = iqr_fences(q1, q3, threshold)
        if spread == 0:
            issues.append(warning("ZERO_IQR", "The interquartile range is zero, so IQR detection is unavailable."))
        else:
            lower, upper = finite(lower_fence), finite(upper_fence)
            if lower is not None and upper is not None:
                flagged = numbers[numbers.lt(lower) | numbers.gt(upper)]
            else:
                issues.append(warning("NUMERIC_OVERFLOW", "IQR fences exceeded the finite numerical range."))
    else:
        centered = _centered(numbers)
        deviation = float(np.std(centered, ddof=0))
        if deviation == 0:
            issues.append(warning("ZERO_STANDARD_DEVIATION", "Population standard deviation is zero."))
        else:
            flagged = numbers[np.abs(centered / deviation) > threshold]
            mean = numeric_aggregate(numbers, "mean")
            sample_deviation = numeric_aggregate(numbers, "std")
            if mean is not None and sample_deviation is not None:
                margin = threshold * (sample_deviation * math.sqrt((len(numbers) - 1) / len(numbers)))
                lower, upper = finite(mean - margin), finite(mean + margin)
            if lower is None or upper is None:
                issues.append(warning("BOUNDARIES_UNAVAILABLE", "Standardized scores are valid but a boundary exceeded the finite range."))
    samples = [] if flagged is None else [
        {"version_id": request.version_id, "row_position": int(position), "value": float(value)}
        for position, value in flagged.iloc[:request.sample_limit].items()
    ]
    n = len(flagged) if flagged is not None else None
    if n is not None and len(samples) < n:
        issues.append(warning("OUTLIER_SAMPLES_LIMITED", "Flag counts use all valid rows. Only the first flagged rows are shown."))
    return output(request.method, "linear_iqr_fences" if request.method == "iqr" else "population_z_score",
                  [request.column], {"threshold": threshold, "sample_limit": request.sample_limit},
                  {"valid_count": len(numbers), "potential_outlier_count": n,
                   "potential_outlier_percentage": 100 * n / len(numbers) if n is not None else None,
                   "lower": lower, "upper": upper, "samples": samples,
                   "limitations": ["Potential outliers require investigation."]},
                  observations={request.column: observed}, issues=issues, available=n is not None)
