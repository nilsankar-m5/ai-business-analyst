"""Aggregation plans shared by temporal, grouping and chart operations."""

from dataclasses import dataclass, field
import math

import numpy as np

from analytics.contracts import AggregateMetric, AnalyticalWarning
from analytics.kpis import IDS, KPI_REGISTRY, evaluate_kpi, resolve_inputs
from analytics.selection import effective_role, numeric_observations, require_columns
from analytics.statistics import column_warnings, counts, finite, stable_sum
from services.dataset_profiling import ROLES, NUMERIC_ROLES, json_value, missing_mask, scalar_kind
from services.import_validation import ImportValidationError


@dataclass
class Measurement:
    value: float | int | None = None
    denominator: float | int | None = None
    units: dict = field(default_factory=dict)
    observations: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)

    def record(self):
        return {
            "value": self.value, "denominator": self.denominator, "units": self.units,
            "observations": {role: value.model_dump() for role, value in self.observations.items()},
            "warnings": [warning.model_dump(exclude_none=True) for warning in self.warnings],
        }


def warning(code, message, column=None):
    return AnalyticalWarning(code=code, message=message, column=column)


def reject(code, message):
    raise ImportValidationError(code, message)


def require_numeric(frame, corrected, columns):
    require_columns(frame, columns)
    for name in columns:
        # Explicit selection can analyze mixed values, except for fields the user explicitly marked categorical.
        if name in corrected and corrected[name] in ROLES - NUMERIC_ROLES:
            reject("INCOMPATIBLE_ANALYTICAL_ROLE", "A selected numerical column has a nonnumeric corrected role.")


def typed_key(value):
    kind = scalar_kind(value)
    scalar = json_value(value)
    return (kind, scalar) if scalar is not None and kind != "other" else None


def aligned_units(measurements):
    return len({tuple(sorted(record.units.items())) for record in measurements if record.value is not None}) <= 1


class MetricPlan:
    def __init__(self, metric, frame, corrected):
        self.metric = metric
        self.warnings = []
        self.mappings = {}
        self.definition = None
        if isinstance(metric, AggregateMetric):
            if metric.column is None and metric.aggregation != "count":
                reject("INVALID_AGGREGATION", "Select a column for this aggregation.")
            if metric.aggregation in {"count", "distinct_count"} and (metric.unit or metric.unit_column):
                reject("INVALID_AGGREGATION", "Counts use the unit observations.")
            self.columns = [column for column in (metric.column, metric.unit_column) if column is not None]
            require_columns(frame, self.columns)
            if metric.column and metric.aggregation not in {"count", "distinct_count"}:
                require_numeric(frame, corrected, [metric.column])
            self.method = metric.aggregation
            self.formula = metric.aggregation
            self.additive = metric.aggregation in {"sum", "count"}
        else:
            self.definition = KPI_REGISTRY.get(metric.kpi)
            if self.definition is None:
                reject("UNKNOWN_KPI", "Select a supported business KPI.")
            roles = {}
            if {"revenue", "quantity"} & (set(self.definition.required_roles) - metric.mappings.keys()):
                roles = {name: effective_role(frame[name], corrected) for name in frame}
            self.mappings, self.warnings = resolve_inputs(self.definition, frame, roles, metric)
            self.columns = [*self.mappings.values(), *metric.unit_columns.values()]
            self.method = self.definition.aggregation
            self.formula = self.definition.identifier
            self.additive = self.definition.additive
            require_numeric(frame, corrected, [name for role, name in self.mappings.items() if role not in IDS])

    def parameters(self):
        values = self.metric.model_dump()
        if self.definition is not None:
            values.update(mappings=self.mappings, formula=self.definition.formula)
        return values

    def measure(self, frame):
        if self.warnings:
            return Measurement(warnings=self.warnings)
        if self.definition is not None:
            return Measurement(*evaluate_kpi(self.definition, frame, self.mappings, self.metric))
        metric = self.metric
        method = metric.aggregation
        if metric.column is None:
            return Measurement(len(frame) if len(frame) else None, units={"result": "observations"},
                               observations={"rows": counts(len(frame), len(frame), 0)})
        series = frame[metric.column]
        if method in {"count", "distinct_count"}:
            missing = missing_mask(series)
            keys = [key for value in series[~missing] if (key := typed_key(value)) is not None]
            observations = counts(len(series), len(keys), int(missing.sum()))
            value = len(keys) if method == "count" else len(set(keys))
            return Measurement(value if len(series) else None, units={"result": "observations"},
                               observations={metric.column: observations},
                               warnings=column_warnings(observations, metric.column))
        numbers, missing = numeric_observations(series)
        observations = counts(len(series), len(numbers), missing)
        issues = column_warnings(observations, metric.column)
        result = Measurement(observations={metric.column: observations}, warnings=issues)
        unit = metric.unit
        if metric.unit_column:
            supplied = frame[metric.unit_column]
            observed = {value.strip() for value in supplied if isinstance(value, str) and value.strip()}
            if len(observed) != 1 or not supplied.map(lambda value: isinstance(value, str) and bool(value.strip())).all() or (
                unit is not None and observed != {unit}
            ):
                issues.append(warning("INCOMPATIBLE_UNITS", "The aggregation requires one known common unit."))
                return result
            unit = next(iter(observed))
        if unit:
            result.units = {"result": unit}
        if numbers.empty:
            return result
        if method == "std" and len(numbers) == 1:
            issues.append(warning("INSUFFICIENT_SAMPLE", "Sample standard deviation requires at least two values."))
            return result
        result.value = numeric_aggregate(numbers, method)
        if method == "mean":
            result.denominator = len(numbers)
        if method == "std":
            result.denominator = len(numbers) - 1
        if result.value is None:
            issues.append(warning("NUMERIC_OVERFLOW", "The aggregate exceeded the finite numerical range."))
        return result


def numeric_aggregate(numbers, method):
    if method == "sum":
        return stable_sum(numbers)
    lower, upper = float(numbers.min()), float(numbers.max())
    if method == "min":
        return lower
    if method == "max":
        return upper
    if method == "median":
        ordered = np.sort(numbers.to_numpy())
        middle = len(ordered) // 2
        return float(ordered[middle]) if len(ordered) % 2 else math.fsum(
            (float(ordered[middle - 1]) / 2, float(ordered[middle]) / 2)
        )
    if method == "mean":
        total = stable_sum(numbers)
        return total / len(numbers) if total is not None else stable_sum(numbers / len(numbers))
    scale = max(abs(lower), abs(upper))
    if scale == 0:
        return 0.0
    center = lower / 2 + upper / 2
    return finite(float(((numbers - center) / scale).std(ddof=1)) * scale)


def output(formula, method, columns, parameters, values, *, units=None, observations=None, issues=(), available=True):
    return {
        "formula_id": formula, "method": method, "method_version": "1.0.0",
        "status": ("partial" if issues else "ok") if available else "unavailable",
        "input_columns": list(dict.fromkeys(columns)), "parameters": parameters, "values": values,
        "units": units or {}, "observations": observations or {}, "warnings": list(issues),
    }
