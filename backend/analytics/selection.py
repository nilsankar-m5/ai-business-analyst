"""Read-only dataset resolution, role lookup and typed row filters."""

from contextlib import closing
from dataclasses import dataclass
from numbers import Integral

import numpy as np
import pandas as pd

from analytics.calendar import dates_utc, in_period, period_bounds
from database.repositories import dataset_columns
from services.dataset_profiling import inspect_column, missing_mask, scalar_kind
from services.import_validation import ImportValidationError


def load_selection(storage, request):
    scope = (request.project_id, request.dataset_id, request.version_id)
    version = storage.get_version(*scope)
    try:
        frame = storage.load_frame(*scope)
    except OSError as error:
        raise ImportValidationError(
            "ANALYTICAL_ARTIFACT_UNAVAILABLE", "The selected dataset artifact could not be read.", 422,
        ) from error
    with closing(storage.connect()) as db:
        roles = {
            row["name"]: row["semantic_role"]
            for row in dataset_columns.list_for_version(db, *scope)
            if row["semantic_role"] is not None
        }
    return version, frame, roles


@dataclass(frozen=True)
class VerifiedSelection:
    scope: tuple[str, str, str]
    version: dict
    frame: pd.DataFrame
    roles: dict

    @classmethod
    def load(cls, storage, request):
        return cls((request.project_id, request.dataset_id, request.version_id), *load_selection(storage, request))

    def for_request(self, request):
        if self.scope != (request.project_id, request.dataset_id, request.version_id):
            raise ImportValidationError("NOT_FOUND", "The requested dataset version was not found.", 404)
        return self.version.copy(), self.frame.copy(deep=True), self.roles.copy()


def require_columns(frame, columns):
    if any(column not in frame.columns for column in columns):
        raise ImportValidationError("INVALID_ANALYTICAL_COLUMN", "Select columns from the requested version.")


def effective_role(series, corrected):
    return corrected.get(series.name) or inspect_column(series)[6]


def select_rows(frame, filters):
    require_columns(frame, (rule.column for rule in filters))
    if not filters:
        return frame
    selected = pd.Series(True, index=frame.index)
    for rule in filters:
        selected &= _filter_mask(frame[rule.column], rule)
    return frame.loc[selected]


def _filter_mask(series, rule):
    missing = missing_mask(series)
    value, operator = rule.value, rule.operator
    if operator in {"is_missing", "is_not_missing"} and value is None:
        return missing if operator == "is_missing" else ~missing
    if operator in {"equals", "not_equals"} and value is not None and not isinstance(value, list):
        kind = scalar_kind(value)
        matches = series.map(lambda item: scalar_kind(item) == kind and item == value).fillna(False).astype(bool)
        return ~missing & (matches if operator == "equals" else ~matches)
    if operator == "in" and isinstance(value, list) and 1 <= len(value) <= 50:
        keys = {(scalar_kind(item), item) for item in value}
        return ~missing & series.map(lambda item: (scalar_kind(item), item) in keys).astype(bool)
    if operator == "date_range" and isinstance(value, list) and len(value) == 2 and all(
        isinstance(item, str) for item in value
    ):
        return in_period(dates_utc(series), period_bounds(*value))
    comparisons = {"gt": "gt", "gte": "ge", "lt": "lt", "lte": "le"}
    if operator in comparisons and type(value) in (float, int):
        numbers, _ = numeric_observations(series)
        try:
            number = float(value)
            if np.isfinite(number) and (type(value) is float or int(number) == value):
                return getattr(numbers, comparisons[operator])(number).reindex(series.index, fill_value=False)
        except OverflowError:
            pass
    raise ImportValidationError("INVALID_ANALYTICAL_FILTER", "The filter value is incompatible with its operator.")


def numeric_observations(series):
    """Keep finite real scalars, without parsing numeric-looking text."""
    missing = missing_mask(series)
    present = series[~missing]

    def real_value(value):
        if scalar_kind(value) != "number":
            return np.nan
        try:
            number = float(value)
            if isinstance(value, Integral) and (not np.isfinite(number) or int(number) != int(value)):
                return np.nan
            return number
        except (ValueError, OverflowError):
            return np.nan

    integer_dtype = pd.api.types.is_integer_dtype(present.dtype)
    safe_integers = integer_dtype and (
        present.empty or -(2 ** 53) <= int(present.min()) <= int(present.max()) <= 2 ** 53
    )
    if pd.api.types.is_float_dtype(present.dtype) or safe_integers:
        numbers = present.astype("float64")
    else:
        numbers = present.map(real_value).astype("float64")
    return numbers[np.isfinite(numbers)], int(missing.sum())
