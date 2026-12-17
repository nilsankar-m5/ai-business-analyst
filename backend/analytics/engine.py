"""Orchestrate reproducible analytics and attach non-deterministic evidence metadata."""

from datetime import UTC, datetime
from uuid import uuid4

from pydantic import TypeAdapter

from analytics.charts import chart
from analytics.contracts import (
    AnalyticalResult, AnalyticalWarning, Calculation, ChartReference, Evidence, KPIRequest, Request,
)
from analytics.diagnostics import correlation, group_comparison, outliers
from analytics.kpis import KPI_REGISTRY, evaluate_kpi, resolve_inputs
from analytics.selection import effective_role, load_selection, require_columns, select_rows
from analytics.statistics import categorical, numerical
from analytics.temporal import period_comparison, trend
from services.dataset_profiling import inspect_column
from services.import_validation import ImportValidationError


REQUEST = TypeAdapter(Request)
DIAGNOSTICS = {
    "trend": trend, "period_comparison": period_comparison, "correlation": correlation,
    "group_comparison": group_comparison, "outliers": outliers, "chart": chart,
}


def build_result(calculation: Calculation) -> AnalyticalResult:
    result_id = uuid4()
    evidence = Evidence(id=uuid4(), result_id=result_id, generated_at=datetime.now(UTC),
                        calculation=calculation)
    reference = ChartReference(
        dataset_id=calculation.dataset_id, version_id=calculation.version_id, evidence_ids=[evidence.id],
    ) if calculation.operation == "chart" else None
    return AnalyticalResult(id=result_id, evidence=evidence, chart_reference=reference)


class AnalyticalEngine:
    def __init__(self, storage):
        self.storage = storage

    def execute(self, request, *, selection=None):
        request = REQUEST.validate_python(request)
        version, frame, corrected = (load_selection(self.storage, request) if selection is None
                                     else selection.for_request(request))
        # Row references are positions within the verified version, even for persisted custom indexes.
        frame = frame.reset_index(drop=True)
        selected = select_rows(frame, request.filters)
        if isinstance(request, KPIRequest):
            output = self._kpi(frame, selected, corrected, request)
        elif request.operation == "statistics":
            output = self._statistics(frame, selected, corrected, request)
        else:
            output = DIAGNOSTICS[request.operation](frame, selected, corrected, request)
        output["input_columns"] = list(dict.fromkeys([
            *output["input_columns"], *(item.column for item in request.filters),
        ]))
        calculation = Calculation(
            project_id=request.project_id, dataset_id=request.dataset_id, version_id=version["id"],
            version_sha256=version["sha256"], operation=request.operation, filters=request.filters,
            input_rows=len(frame), selected_rows=len(selected), **output,
        )
        return build_result(calculation)

    @staticmethod
    def _statistics(frame, selected, corrected, request):
        columns = list(dict.fromkeys(request.columns)) or frame.columns.tolist()
        require_columns(frame, columns)
        warnings = []
        observations = {}
        summaries = {}
        missing_cells = 0
        for name in columns:
            kind = request.kind
            if kind == "auto":
                _, _, types, _, _, _, suggested, _ = inspect_column(frame[name])
                role = corrected.get(name, suggested)
                kind = "numeric" if "number" in types and role not in {
                    "identifier", "category", "geography", "datetime", "text"
                } else "categorical"
            if kind == "numeric":
                values, count, issues = numerical(selected[name], request.percentiles, request.frequency_limit)
            else:
                values, count, issues = categorical(selected[name], request.frequency_limit)
            summaries[name] = {"kind": kind, **values}
            observations[name] = count
            warnings.extend(issues)
            missing_cells += count.missing
        status = "partial" if warnings else "ok"
        if not any(count.valid for count in observations.values()):
            status = "unavailable"
            if not columns:
                warnings.append(AnalyticalWarning(code="NO_COLUMNS", message="No columns are available."))
        return {
            "status": status, "formula_id": "descriptive_summary", "method": "linear_quantiles_and_typed_frequencies",
            "input_columns": list(dict.fromkeys([*columns, *(rule.column for rule in request.filters)])),
            "parameters": {"kind": request.kind, "percentiles": sorted(set(request.percentiles)),
                           "frequency_limit": request.frequency_limit},
            "units": {}, "values": {
                "row_count": len(selected), "column_count": len(frame.columns),
                "summarized_column_count": len(columns), "missing_cells": missing_cells,
                "valid_cells": sum(count.valid for count in observations.values()),
                "columns": summaries,
            }, "observations": observations, "warnings": warnings,
        }

    @staticmethod
    def _kpi(frame, selected, corrected, request):
        definition = KPI_REGISTRY.get(request.kpi)
        if definition is None:
            raise ImportValidationError("UNKNOWN_KPI", "Select a supported business KPI.")
        roles = {name: effective_role(frame[name], corrected) for name in frame} if (
            any(role not in request.mappings for role in definition.required_roles)
        ) else {}
        mappings, warnings = resolve_inputs(definition, frame, roles, request)
        value = denominator = None
        units, observations = {}, {}
        if not warnings:
            value, denominator, units, observations, warnings = evaluate_kpi(definition, selected, mappings, request)
        columns = list(dict.fromkeys([
            *mappings.values(), *request.unit_columns.values(), *(rule.column for rule in request.filters),
        ]))
        return {
            "status": "ok" if value is not None else "unavailable", "formula_id": definition.identifier,
            "method": definition.aggregation, "input_columns": columns, "parameters": {
                "grain": request.grain, "mappings": mappings, "declared_units": request.units,
                "unit_columns": request.unit_columns,
            }, "units": units, "denominator": denominator,
            "values": {"value": value, "formula": definition.formula},
            "observations": observations, "warnings": warnings,
        }
