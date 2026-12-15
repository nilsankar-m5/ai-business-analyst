"""Validated, explicit transformations over an independent DataFrame."""

from decimal import Decimal, InvalidOperation
from typing import Annotated, Literal
import sys
import re

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, TypeAdapter, ValidationError

from services.dataset_profiling import (
    date_values, finite_mask, json_value, missing_mask, numeric_values, scalar_kind,
)
from services.import_validation import ImportValidationError, validate_frame


Name = Annotated[str, Field(min_length=1, max_length=512)]
Names = Annotated[list[Name], Field(min_length=1, max_length=512)]
Text = Annotated[str, Field(max_length=4096)]
Scalar = Text | bool | Annotated[int, Field(ge=-(2**63), lt=2**63)] | FiniteFloat


class Operation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class DropDuplicates(Operation):
    kind: Literal["drop_duplicates"]
    columns: Names | None = None
    keep: Literal["first", "last"] = "first"


class DropMissing(Operation):
    kind: Literal["drop_missing"]
    columns: Names
    how: Literal["any", "all"] = "any"


class FillMissing(Operation):
    kind: Literal["fill_missing"]
    column: Name
    value: Scalar


class Impute(Operation):
    kind: Literal["impute"]
    column: Name
    method: Literal["mean", "median", "mode"]


class Trim(Operation):
    kind: Literal["trim"]
    columns: Names


class Capitalize(Operation):
    kind: Literal["change_case"]
    columns: Names
    case: Literal["lower", "upper", "title"]


class Replace(Operation):
    kind: Literal["replace"]
    column: Name
    old: Scalar
    new: Scalar | None


class Convert(Operation):
    kind: Literal["convert"]
    column: Name
    dtype: Literal["string", "integer", "number", "boolean", "datetime"]


class Rename(Operation):
    kind: Literal["rename"]
    column: Name
    new_name: Name


class DropColumns(Operation):
    kind: Literal["drop_columns"]
    columns: Names


CleaningOperation = Annotated[
    DropDuplicates | DropMissing | FillMissing | Impute | Trim | Capitalize
    | Replace | Convert | Rename | DropColumns, Field(discriminator="kind")
]
_OPERATIONS = TypeAdapter(Annotated[list[CleaningOperation], Field(min_length=1, max_length=20)])


def _invalid(message):
    return ImportValidationError("INVALID_CLEANING", message)


def validate_operations(operations):
    try:
        return _OPERATIONS.validate_python(operations)
    except ValidationError as error:
        details = [
            {"location": list(item["loc"]), "rule": item["type"]}
            for item in error.errors(include_url=False, include_context=False, include_input=False)
        ]
        raise ImportValidationError(
            "INVALID_CLEANING", "Cleaning operations failed parameter validation.", issues=details
        ) from None


def _columns(frame, columns):
    if len(set(columns)) != len(columns) or not set(columns).issubset(frame.columns):
        raise _invalid("Select distinct columns present at this cleaning step.")
    return columns


def _mask_ids(mask):
    return mask.index[mask.fillna(False)]


def _matched(series, value):
    kind = scalar_kind(value)
    return series.map(
        lambda cell: scalar_kind(cell) == kind and cell is not pd.NA
        and cell is not pd.NaT and cell == value
    ).fillna(False)


def _assign(frame, column, mask, value, limits):
    series = frame[column]
    present = series[~missing_mask(series)]
    if value is not None and not present.empty:
        kinds = {scalar_kind(cell) for cell in present}
        if len(kinds) != 1 or scalar_kind(value) not in kinds:
            raise _invalid("Value is incompatible with the column. Convert the column first.")
    # Nullable columns retain their dtype. Explicit conversion handles fractional imputations.
    if isinstance(value, str):
        selected = series[mask]
        added = max(0, len(selected) * sys.getsizeof(value) - sum(map(sys.getsizeof, selected)))
        if frame.memory_usage(index=True, deep=True).sum() + added > limits.max_memory_bytes:
            raise ImportValidationError("RESOURCE_LIMIT", "The replacement would exceed the memory limit.")
    frame.loc[mask, column] = value


def _integer(value):
    if abs(Decimal(str(value))) > 2**63:
        raise ValueError
    number = Decimal(str(value))
    if not number.is_finite() or number != number.to_integral_value() or not -(2**63) <= number < 2**63:
        raise ValueError
    return int(number)


def _convert(series, dtype):
    missing = missing_mask(series)
    present = series[~missing]
    if dtype == "string":
        return series.mask(missing).astype("string")
    if dtype == "integer":
        if any(scalar_kind(value) not in {"number", "text"} for value in present):
            raise _invalid("Some values cannot be converted to integers.")
        try:
            return pd.Series(pd.array([_integer(value) for value in present], dtype="Int64"),
                             index=present.index).reindex(series.index)
        except (ValueError, InvalidOperation, OverflowError):
            raise _invalid("Some values cannot be converted to signed 64-bit integers.") from None
    if dtype == "number":
        converted = numeric_values(present)
        if not finite_mask(converted).all():
            raise _invalid("Some values cannot be converted to finite numbers.")
        floating = converted.astype("Float64")
        if any(
            Decimal.from_float(float_value) != Decimal(str(value).strip())
            for float_value, value in zip(floating.to_numpy(dtype="float64"), present)
            if re.fullmatch(r"[+-]?\d+", str(value).strip())
        ):
            raise _invalid("Numerical conversion would lose integer precision.")
        return floating.reindex(series.index)
    if dtype == "datetime":
        converted = date_values(present)
        if converted.isna().any():
            raise _invalid("Some values cannot be converted to ISO date/time.")
        return converted.reindex(series.index)
    if dtype == "boolean":
        values = {"true": True, "false": False, "1": True, "0": False}
        converted = present.map(lambda value: values.get(str(value).strip().casefold()))
        if converted.isna().any():
            raise _invalid("Boolean conversion accepts true, false, 1 and 0.")
        return converted.astype("boolean").reindex(series.index)
    raise _invalid("Unknown conversion target.")


def _impute(series, method):
    present = series[~missing_mask(series)]
    if present.empty:
        raise _invalid("Imputation requires observed values.")
    if method == "mode":
        if len({scalar_kind(value) for value in present}) != 1:
            raise _invalid("Mode imputation requires compatible observed values.")
        modes = present.mode()
        if len(modes) != 1:
            raise _invalid("Mode is ambiguous. Select an explicit fill value.")
        return modes.iloc[0]
    if not pd.api.types.is_numeric_dtype(series.dtype) or pd.api.types.is_bool_dtype(series.dtype):
        raise _invalid("Mean and median imputation require a numerical column.")
    if not finite_mask(present).all():
        raise _invalid("Resolve non-finite values before imputation.")
    with np.errstate(over="ignore", invalid="ignore"):
        value = present.mean() if method == "mean" else present.median()
    if json_value(value) is None:
        raise _invalid("The imputation statistic is undefined.")
    return value


def _apply(frame, operation, limits):
    if isinstance(operation, DropDuplicates):
        subset = _columns(frame, operation.columns) if operation.columns is not None else None
        index = _mask_ids(frame.duplicated(subset=subset, keep=operation.keep))
        return frame.drop(index=index), index
    if isinstance(operation, DropMissing):
        columns = _columns(frame, operation.columns)
        mask = missing_mask(frame[columns[0]])
        for name in columns[1:]:
            if operation.how == "any":
                mask |= missing_mask(frame[name])
            else:
                mask &= missing_mask(frame[name])
        index = frame.index[mask]
        return frame.drop(index=index), index
    if isinstance(operation, (Trim, Capitalize)):
        affected = set()
        for name in _columns(frame, operation.columns):
            series = frame[name]
            present = series[series.notna()]
            if not all(isinstance(value, str) for value in present):
                raise _invalid("Text transformations require a text column.")
            if present.empty:
                continue
            transformed = present.str.strip() if isinstance(operation, Trim) else (
                {"lower": present.str.lower, "upper": present.str.upper, "title": present.str.title}[operation.case]()
            )
            changed = transformed.ne(present)
            frame.loc[transformed.index[changed], name] = transformed[changed]
            affected.update(transformed.index[changed])
        return frame, affected
    if isinstance(operation, DropColumns):
        columns = _columns(frame, operation.columns)
        if len(columns) == len(frame.columns):
            raise _invalid("A dataset version must retain at least one column.")
        return frame.drop(columns=columns), ()
    name = _columns(frame, [operation.column])[0]
    series = frame[name]
    if isinstance(operation, Rename):
        if operation.new_name != operation.new_name.strip() or not operation.new_name:
            raise _invalid("Provide a non-blank column name without surrounding whitespace.")
        if operation.new_name in frame.columns and operation.new_name != name:
            raise _invalid("The destination column name already exists.")
        return frame.rename(columns={name: operation.new_name}), ()
    if isinstance(operation, Convert):
        converted = _convert(series, operation.dtype)
        frame[name] = converted
        if converted.dtype != series.dtype:
            return frame, frame.index
        return frame, _mask_ids(~(converted.eq(series).fillna(False) | (converted.isna() & series.isna())))
    if isinstance(operation, Replace):
        mask = _matched(series, operation.old)
        mask &= ~_matched(series, operation.new)
        value = operation.new
    else:
        mask = missing_mask(series)
        value = operation.value if isinstance(operation, FillMissing) else None
        if mask.any() and isinstance(operation, Impute):
            value = _impute(series, operation.method)
            if pd.api.types.is_integer_dtype(series.dtype):
                if value != int(value):
                    raise _invalid("Convert the integer column to number before fractional imputation.")
                value = int(value)
    if mask.any():
        _assign(frame, name, mask, value, limits)
    return frame, _mask_ids(mask)


def summarize(frame):
    return {
        "rows": len(frame), "columns": len(frame.columns),
        "missing_cells": sum(int(missing_mask(frame[name]).sum()) for name in frame.columns),
        "duplicate_rows": int(frame.duplicated().sum()),
    }


def apply_cleaning(frame, operations, limits):
    """Keep row positions stable for previews, including after row deletion."""
    validate_frame(frame, limits)
    working = frame.copy(deep=True)
    working.index = pd.RangeIndex(len(working))
    affected = set()
    counts = []
    for operation in operations:
        try:
            working, changed = _apply(working, operation, limits)
            validate_frame(working, limits)
        except ImportValidationError:
            raise
        except (TypeError, ValueError, OverflowError):
            raise _invalid("The operation is incompatible with the current column values.") from None
        affected.update(changed)
        counts.append({"kind": operation.kind, "affected_rows": len(changed)})
    return working, affected, counts
