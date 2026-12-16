"""Deterministic summaries with explicit missing and invalid observations."""

from collections import Counter
from decimal import Decimal, localcontext
import math

import numpy as np
import pandas as pd

from analytics.contracts import AnalyticalWarning, Observations
from analytics.selection import numeric_observations
from services.dataset_profiling import json_value, missing_mask, scalar_kind


def finite(value):
    return float(value) if math.isfinite(value) else None


def stable_sum(values):
    try:
        return finite(math.fsum(values))
    except OverflowError:
        with localcontext() as context:
            context.prec = 1100  # Enough to sum finite binary64 values across the full exponent range.
            return finite(float(sum(map(Decimal.from_float, map(float, values)), Decimal(0))))


def counts(total, valid, missing):
    return Observations(total=total, valid=valid, missing=missing,
                        invalid=total - valid - missing, excluded=total - valid)


def column_warnings(observations, column):
    warnings = []
    if observations.missing:
        warnings.append(AnalyticalWarning(code="MISSING_OBSERVATIONS", message="Missing values were excluded.", column=column))
    if observations.invalid:
        warnings.append(AnalyticalWarning(code="INVALID_OBSERVATIONS", message="Invalid values were excluded.", column=column))
    if not observations.valid:
        warnings.append(AnalyticalWarning(code="NO_VALID_OBSERVATIONS", message="No valid observations remain.", column=column))
    return warnings


def _quantile(ordered, percentage):
    position = (len(ordered) - 1) * (percentage / 100)
    lower = int(position)
    weight = position - lower
    if not weight:
        return float(ordered[lower])
    return math.fsum((float(ordered[lower]) * (1 - weight), float(ordered[lower + 1]) * weight))


def numerical(series, percentiles=(), mode_limit=20):
    numbers, missing = numeric_observations(series)
    observations = counts(len(series), len(numbers), missing)
    warnings = column_warnings(observations, str(series.name))
    fields = ("sum", "mean", "median", "minimum", "maximum", "range", "sample_variance",
              "population_variance", "sample_standard_deviation", "population_standard_deviation",
              "interquartile_range", "coefficient_of_variation")
    values = dict.fromkeys(fields)
    values.update(count=len(series), modes=[], mode_count=0, mode_frequency=None,
                  quartiles=dict.fromkeys(("q1", "q2", "q3")),
                  percentiles=[{"percentile": p, "value": None} for p in sorted(set(percentiles))])
    if numbers.empty:
        return values, observations, warnings

    ordered = np.sort(numbers.to_numpy())
    minimum, maximum = float(ordered[0]), float(ordered[-1])
    scale = max(abs(minimum), abs(maximum))
    center = minimum / 2 + maximum / 2
    # Center before scaling to retain small variation around large offsets.
    centered = (ordered - center) / scale if scale else ordered
    size = len(ordered)
    total = stable_sum(ordered)
    scaled_mean = math.fsum(centered) / size
    mean = total / size if total is not None and total != 0.0 else (
        0.0 if total == 0.0 else float(np.clip(center + scaled_mean * scale, minimum, maximum))
    )
    pop_dev = float(np.std(centered)) * scale
    sample_dev = float(np.std(centered, ddof=1)) * scale if size > 1 else None
    q1, median, q3 = (_quantile(ordered, p) for p in (25, 50, 75))
    distinct, frequencies = np.unique(ordered, return_counts=True)
    highest = int(frequencies.max())
    modes = distinct[frequencies == highest] if highest > 1 else np.array([])
    values.update(
        sum=total, mean=mean, median=median, minimum=minimum, maximum=maximum,
        range=finite(maximum - minimum), sample_variance=finite(sample_dev * sample_dev) if size > 1 else None,
        population_variance=finite(pop_dev * pop_dev), sample_standard_deviation=finite(sample_dev) if size > 1 else None,
        population_standard_deviation=finite(pop_dev), interquartile_range=finite(q3 - q1),
        coefficient_of_variation=finite(sample_dev / mean) if size > 1 and mean > 0 else None,
        modes=[float(value) for value in modes[:mode_limit]], mode_count=len(modes),
        mode_frequency=highest if len(modes) else None, quartiles={"q1": q1, "q2": median, "q3": q3},
        percentiles=[{"percentile": p, "value": _quantile(ordered, p)} for p in sorted(set(percentiles))],
    )
    if size == 1:
        warnings.append(AnalyticalWarning(code="INSUFFICIENT_SAMPLE", message="Sample dispersion requires at least two values.", column=str(series.name)))
    if mean <= 0:
        warnings.append(AnalyticalWarning(code="NONPOSITIVE_MEAN", message="Coefficient of variation requires a positive mean.", column=str(series.name)))
    if any(values[key] is None for key in ("sum", "range", "population_variance", "interquartile_range")) or (
        size > 1 and (values["sample_variance"] is None or (mean > 0 and values["coefficient_of_variation"] is None))
    ):
        warnings.append(AnalyticalWarning(code="NUMERIC_OVERFLOW", message="Results outside the finite floating-point range are unavailable.", column=str(series.name)))
    if len(modes) > mode_limit:
        warnings.append(AnalyticalWarning(code="MODES_TRUNCATED", message="Only the first requested number of modes is returned.", column=str(series.name)))
    return values, observations, warnings


def categorical(series, limit=20):
    missing = missing_mask(series)
    frequencies = Counter()
    for value in series[~missing]:
        kind = scalar_kind(value)
        public = json_value(value)
        if public is not None and kind != "other":
            frequencies[kind, public] += 1
    valid = sum(frequencies.values())
    observations = counts(len(series), valid, int(missing.sum()))
    warnings = column_warnings(observations, str(series.name))
    entries = frequencies.most_common(limit)
    distribution = [
        {"kind": kind, "value": json_value(value, max_text=256), "count": count,
         "label_truncated": isinstance(value, str) and len(value) > 256,
         "relative_frequency": count / valid, "percentage": 100 * count / valid}
        for (kind, value), count in entries
    ]
    if len(frequencies) > limit:
        warnings.append(AnalyticalWarning(code="FREQUENCIES_TRUNCATED", message="The distribution is capped. Frequencies use all valid observations.", column=str(series.name)))
    return {
        "unique_count": len(frequencies), "missing_count": observations.missing,
        "frequency_denominator": valid, "distribution": distribution,
        "most_frequent": [entry for entry in distribution if entry["count"] == entries[0][1]],
        "omitted_observations": valid - sum(count for _, count in entries),
    }, observations, warnings
