"""Confirmed observations and context-dependent quality flags."""

import numpy as np

from services.dataset_profiling import (
    NUMERIC_ROLES, date_values, duplicate_rows, enforce_limits, finite_mask,
    inspect_column, numeric_values, scalar_kind,
)
from services.import_validation import ImportLimits


def iqr_fences(q1, q3, multiplier=1.5):
    """Return the spread and Tukey fences for the supplied quartiles."""
    spread = q3 - q1
    return spread, q1 - multiplier * spread, q3 + multiplier * spread


def assess_data_quality(frame, *, dataset_id=None, version_id=None, roles=None, limits=None):
    enforce_limits(frame, limits or ImportLimits())
    roles = roles or {}
    issues = []

    def add(code, count, columns, rationale, action, *, potential=False, severity="warning"):
        if count:
            issues.append({
                "code": code, "count": int(count), "columns": columns,
                "classification": "potential" if potential else "confirmed",
                "severity": severity, "rationale": rationale, "recommended_action": action,
            })

    duplicates = duplicate_rows(frame)
    add("duplicate_rows", duplicates, [],
        "Exact rows repeated after their first occurrence.", "Review before removing repeated rows.")
    for name in frame.columns:
        missing, present, kinds, logical, numbers, dates, role, _ = inspect_column(frame[name])
        role = roles.get(name) or role
        columns = [name]
        add("missing_values", missing.sum(), columns,
            "Null or blank cells were observed.", "Review whether these values should remain missing.")
        if present.empty:
            continue

        if role == "identifier":
            add("duplicate_identifier", present.duplicated().sum(), columns,
                "A potential identifier repeats after its first occurrence.",
                "Check the intended record grain and identifier scope.", potential=True)

        if "text" in kinds or frame[name].dtype.kind in {"O", "U", "S"}:
            text = frame[name][frame[name].map(lambda value: isinstance(value, str))]
            trimmed = text.str.strip() if not text.empty else text
            add("surrounding_whitespace", (trimmed != text).sum(), columns,
                "Text changes when leading or trailing whitespace is removed.",
                "Review and trim whitespace where it has no business meaning.")
            if not trimmed.empty:
                trimmed = trimmed[trimmed.ne("")]
                variants = trimmed.groupby(trimmed.str.casefold(), sort=False).transform("nunique")
                add("inconsistent_capitalization", (variants > 1).sum(), columns,
                    "These records contain multiple spellings that match after case folding.",
                    "Check whether case carries meaning before standardizing it.", potential=True)
        if len(kinds) > 1:
            add("mixed_types", len(present), columns,
                "More than one scalar type was observed. The count covers all non-missing cells.",
                "Confirm the intended type and review incompatible values.", potential=True)

        if role in NUMERIC_ROLES or (logical == "number" and role != "identifier"):
            numbers = numeric_values(present) if numbers is None else numbers
            finite = finite_mask(numbers)
            add("invalid_numeric", (~finite).sum(), columns,
                "Values fail finite numerical conversion for a numerical column.",
                "Review non-numeric or non-finite entries before converting or using them.",
                potential="number" not in kinds and name not in roles)
            valid = numbers[finite]
            if len(valid) >= 4:
                with np.errstate(over="ignore", invalid="ignore"):
                    q1, q3 = valid.quantile([0.25, 0.75], interpolation="linear").tolist()
                    spread, lower, upper = iqr_fences(q1, q3)
                if spread > 0 and np.isfinite([lower, upper]).all():
                    outside = (valid < lower) | (valid > upper)
                    add("potential_outlier", outside.sum(), columns,
                        "Finite values lie outside the 1.5-IQR fences.",
                        "Investigate context and preserve valid unusual values.", potential=True)
        elif numbers is not None:
            nonfinite = present.map(lambda value: scalar_kind(value) == "number") & ~finite_mask(numbers)
            add("invalid_numeric", nonfinite.sum(), columns,
                "Non-finite numerical values were observed.", "Review these values before calculations.")

        if role == "datetime":
            dates = date_values(present) if dates is None else dates
            add("invalid_date", dates.isna().sum(), columns,
                "Values fail the ISO date/time rules for a date/time column.",
                "Check source dates and approved formats.", potential="datetime" not in kinds and name not in roles)

        try:
            distinct = present.nunique()
        except TypeError:
            distinct = None
        if len(present) >= 2 and distinct == 1:
            add("constant_column", len(present), columns,
                "Every non-missing cell has the same value.",
                "Confirm whether the column contains useful context.", potential=True, severity="info")

    return {
        "dataset_id": dataset_id, "version_id": version_id, "row_count": len(frame),
        "column_count": len(frame.columns), "issues": issues,
        "definitions": {
            "counts": "Affected cells or records per rule. Counts can overlap.",
            "outliers": "At least four finite values and positive IQR. Fences are heuristic.",
            "column_expectation": "A corrected role takes precedence over name and data heuristics.",
        },
        "limitations": ["No standardized quality score is applied.",
                        "Role-based validation and potential findings require business review."],
    }
