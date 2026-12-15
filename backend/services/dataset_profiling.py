"""Deterministic descriptive profiling for versioned, tabular business data."""

from collections import Counter
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from numbers import Integral, Real
import math
import re

import numpy as np
import pandas as pd

from services.import_validation import ImportLimits, ImportValidationError, validate_frame


ROLE_TOKENS = {
    "identifier": {"id", "identifier", "uuid", "sku", "key"},
    "datetime": {"date", "time", "timestamp", "datetime"},
    "revenue": {"revenue", "sales", "turnover"},
    "cost": {"cost", "expense", "expenses", "cogs"},
    "profit": {"profit", "earnings", "income"},
    "quantity": {"quantity", "qty", "count", "units", "volume"},
    "price": {"price", "fee", "fare"},
    "percentage": {"percentage", "percent", "pct", "ratio", "rate"},
    "geography": {"country", "region", "city", "state", "latitude", "longitude", "postal", "zip"},
    "category": {"category", "type", "segment", "status", "class"},
}
NUMERIC_ROLES = {"revenue", "cost", "profit", "quantity", "price", "percentage", "measure"}
ROLES = frozenset(ROLE_TOKENS) | NUMERIC_ROLES | {"text"}
_ROLE_HINT = re.compile(r"([a-z0-9])([A-Z])")
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ].+)?\Z")


def json_value(value, *, max_text=None):
    """Convert supported scalars without passing NaN, infinity or objects through."""
    if value is pd.NA or value is pd.NaT or value is None:
        return None
    if isinstance(value, (str, np.str_)):
        return str(value) if max_text is None else str(value)[:max_text]
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, Integral):
        return int(value)
    if isinstance(value, Decimal):
        return str(value) if value.is_finite() else None
    if isinstance(value, Real):
        try:
            return float(value) if math.isfinite(value) else None
        except OverflowError:
            return None
    if isinstance(value, (datetime, date, time, timedelta)):
        return value.isoformat() if hasattr(value, "isoformat") else str(value)
    if isinstance(value, (np.datetime64, np.timedelta64)):
        return None if np.isnat(value) else str(value)
    return None


def missing_mask(series):
    if isinstance(series.dtype, pd.StringDtype):
        return series.isna() | series.str.fullmatch(r"\s*").fillna(False)
    if pd.api.types.is_object_dtype(series.dtype) or isinstance(series.dtype, pd.CategoricalDtype):
        return series.isna() | series.map(
            lambda value: isinstance(value, str) and not value.strip()
        )
    return series.isna()


def scalar_kind(value):
    if isinstance(value, (bool, np.bool_)):
        return "boolean"
    if isinstance(value, (Real, Decimal)):
        return "number"
    if isinstance(value, (datetime, date, np.datetime64)):
        return "datetime"
    if isinstance(value, str):
        return "text"
    return "other"


def _typed_counts(present):
    if not len(present):
        return {}
    dtype = present.dtype
    if pd.api.types.is_bool_dtype(dtype):
        return {"boolean": len(present)}
    if pd.api.types.is_numeric_dtype(dtype) and not pd.api.types.is_complex_dtype(dtype):
        return {"number": len(present)}
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return {"datetime": len(present)}
    if isinstance(dtype, pd.StringDtype):
        return {"text": len(present)}
    return dict(Counter(map(scalar_kind, present)))


def date_values(present):
    candidates = present.map(
        lambda value: value if scalar_kind(value) == "datetime" else (
            value.strip() if isinstance(value, str) and _ISO_DATE.fullmatch(value.strip()) else None
        )
    )
    return pd.to_datetime(candidates, format="ISO8601", errors="coerce", utc=True)


def numeric_values(present):
    if pd.api.types.is_numeric_dtype(present) and not (
        pd.api.types.is_bool_dtype(present) or pd.api.types.is_complex_dtype(present)
    ):
        return present
    candidates = present.map(
        lambda value: value if scalar_kind(value) in {"number", "text"} else None
    )
    return pd.to_numeric(candidates, errors="coerce")


def finite_mask(numbers):
    return pd.Series(
        np.isfinite(numbers.to_numpy(dtype="float64", na_value=np.nan)), index=numbers.index
    )


def inspect_column(series):
    missing = missing_mask(series)
    present = series[~missing]
    kinds = _typed_counts(present)
    name = _ROLE_HINT.sub(r"\1 \2", str(series.name))
    tokens = set(re.findall(r"[a-z0-9]+", name.lower()))
    hint = next((role for role, words in ROLE_TOKENS.items() if tokens & words), None)

    if not kinds:
        logical = "empty"
    elif len(kinds) > 1:
        logical = "mixed"
    else:
        logical = next(iter(kinds))
    numeric = dates = None
    if logical == "datetime" or hint == "datetime" or (
        logical == "text" and present.str.match(r"^\d{4}-\d{2}-\d{2}(?:$|[T ])").any()
    ):
        dates = date_values(present)
        if logical != "mixed" and (hint == "datetime" or dates.notna().all()):
            logical = "datetime"
    if logical == "number" or hint in NUMERIC_ROLES or "number" in kinds:
        numeric = numeric_values(present)
        if logical == "text" and hint in NUMERIC_ROLES and finite_mask(numeric).all():
            logical = "number"
    if hint:
        role, reason = hint, "column-name token"
    elif logical == "datetime":
        role, reason = "datetime", "datetime dtype or consistently parseable ISO dates"
    elif logical == "number":
        role, reason = "measure", "numerical values"
    elif logical == "boolean" or isinstance(series.dtype, pd.CategoricalDtype):
        role, reason = "category", "boolean or categorical dtype"
    else:
        role, reason = "text", "general fallback"
    return missing, present, kinds, logical, numeric, dates, role, reason


def enforce_limits(frame, limits):
    if frame.empty:
        if len(frame) > limits.max_rows or len(frame.columns) > limits.max_columns or (
            frame.memory_usage(index=True, deep=True).sum() > limits.max_memory_bytes
        ):
            raise ImportValidationError("RESOURCE_LIMIT", "The dataset exceeds configured limits.")
        return
    validate_frame(frame, limits)


def _numeric_stats(numbers):
    finite = numbers[finite_mask(numbers)]
    if finite.empty:
        return None
    with np.errstate(over="ignore", invalid="ignore"):
        quartiles = finite.quantile([0.25, 0.5, 0.75], interpolation="linear")
        return {
            "minimum": json_value(finite.min()),
            "maximum": json_value(finite.max()),
            "mean": json_value(finite.mean()),
            "median": json_value(quartiles.loc[0.5]),
            "standard_deviation": json_value(finite.std(ddof=1)) if len(finite) > 1 else None,
            "quartiles": {key: json_value(quartiles.loc[q]) for key, q in (
                ("q1", 0.25), ("q2", 0.5), ("q3", 0.75)
            )},
            "finite_count": len(finite),
        }


def profile_dataset(frame, *, dataset_id=None, version_id=None, roles=None,
                    top_values=5, limits=None):
    enforce_limits(frame, limits or ImportLimits())
    if type(top_values) is not int or not 0 <= top_values <= 10:
        raise ImportValidationError("INVALID_PROFILE_OPTIONS", "Top values must be between 0 and 10.")
    roles = roles or {}
    columns = []
    for position in range(len(frame.columns)):
        series = frame.iloc[:, position]
        missing, present, kinds, logical, numbers, dates, role, reason = inspect_column(series)
        effective = roles.get(series.name) or role
        try:
            unique = int(present.nunique())
        except TypeError:
            unique = None  # Nested or unhashable values are outside scalar summaries.
        if logical == "text" and role == "text" and unique is not None and len(present) >= 4:
            if unique <= min(20, len(present) // 2):
                role, reason = "category", "repeated low-cardinality text"
                effective = roles.get(series.name) or role
        metrics = None
        if logical == "number" and effective in NUMERIC_ROLES and numbers is not None:
            metrics = _numeric_stats(numbers)
        date_range = None
        if effective == "datetime" and dates is not None and dates.notna().any():
            date_range = {"minimum": json_value(dates.min()), "maximum": json_value(dates.max())}
        frequencies = []
        if effective in {"category", "geography"} and top_values and unique is not None:
            counts = present.value_counts(sort=False).sort_values(ascending=False, kind="stable")
            frequencies = [
                {"value": json_value(value, max_text=160), "count": int(count)}
                for value, count in counts[counts.gt(0)].iloc[:top_values].items()
            ]
        columns.append({
            "name": str(series.name), "position": position, "physical_type": str(series.dtype),
            "logical_type": logical, "observed_types": kinds, "non_null_count": len(present),
            "missing_count": int(missing.sum()),
            "missing_percentage": 100 * int(missing.sum()) / len(series) if len(series) else 0.0,
            "unique_count": unique, "cardinality": unique / len(present) if unique is not None and len(present) else None,
            "suggested_role": role, "role_reason": reason, "corrected_role": roles.get(series.name),
            "effective_role": effective, "potential_identifier": role == "identifier" or effective == "identifier",
            "numeric_statistics": metrics, "date_range": date_range,
            "most_frequent_values": frequencies,
        })
    missing = sum(column["missing_count"] for column in columns)
    cells = frame.size
    return {
        "dataset_id": dataset_id, "version_id": version_id,
        "row_count": len(frame), "column_count": len(columns), "missing_cells": missing,
        "missing_percentage": 100 * missing / cells if cells else 0.0,
        "duplicate_rows": duplicate_rows(frame),
        "structure": "tabular",
        "column_type_distribution": dict(Counter(col["logical_type"] for col in columns)),
        "memory_bytes": int(frame.memory_usage(index=True, deep=True).sum()),
        "columns": columns,
        "definitions": {
            "missing": "Pandas nulls and blank or whitespace-only strings",
            "duplicates": "Additional exact rows after the first occurrence, using raw values",
            "cardinality": "Unique non-missing values divided by non-missing rows",
            "numeric": "Finite values only, sample standard deviation and linear quartiles",
            "date": "Datetime values and ISO date/time text, reported in UTC",
        },
        "limitations": [
            "Semantic roles are heuristic suggestions unless explicitly corrected.",
            "Undefined and non-finite statistics are represented by null.",
            "Categorical examples are capped and long text is truncated.",
        ],
    }


def duplicate_rows(frame):
    if frame.empty:
        return 0
    try:
        return int(frame.duplicated().sum())
    except TypeError:
        return None
