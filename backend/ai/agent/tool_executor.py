"""Execute only registered analytics against trusted dataset scope."""

from contextlib import closing
import json
import sqlite3
from typing import Literal

from pydantic import ValidationError

from ai.agent.contracts import AgentContract, AgentError, EvidenceReference, ExecutionContext, ToolCallRequest, ToolExecutionResult
from ai.agent.tool_registry import ANALYTICAL_TOOLS, ProfileRequest, QualityRequest
from analytics.contracts import MAX_SNAPSHOT_BYTES, AnalyticalWarning, Calculation, ChartReference, DatasetScope, EvidenceOperation
from analytics.engine import AnalyticalEngine, build_result
from analytics.selection import load_selection, select_rows
from database.migrations import write_transaction
from database.repositories import analytical_results
from services.data_quality import assess_data_quality
from services.dataset_profiling import profile_dataset
from services.import_validation import ImportValidationError


MAX_INLINE_BYTES = 32_000
_ERROR_CODES = {
    "NOT_FOUND": "tool_scope_unavailable",
    "ANALYTICAL_ARTIFACT_UNAVAILABLE": "tool_scope_unavailable",
    "UNSAFE_STORAGE_KEY": "evidence_unavailable",
    "INTEGRITY_MISMATCH": "evidence_unavailable",
    "RESOURCE_LIMIT": "tool_limit_reached",
    "ANALYTICAL_PERIOD_LIMIT": "tool_limit_reached",
    "ANALYTICAL_GROUP_LIMIT": "tool_limit_reached",
    "INVALID_ANALYTICAL_COLUMN": "invalid_tool_arguments",
    "INVALID_ANALYTICAL_PERIOD": "invalid_tool_arguments",
    "INVALID_ANALYTICAL_FILTER": "invalid_tool_arguments",
    "INVALID_AGGREGATION": "invalid_tool_arguments",
    "INVALID_KPI_PARAMETERS": "invalid_tool_arguments",
    "INVALID_KPI_MAPPING": "invalid_tool_arguments",
    "UNKNOWN_KPI": "invalid_tool_arguments",
    "INCOMPATIBLE_ANALYTICAL_ROLE": "invalid_tool_arguments",
    "INVALID_GROUP_COLUMN": "invalid_tool_arguments",
    "DUPLICATE_ANALYTICAL_COLUMN": "invalid_tool_arguments",
    "INVALID_CHART_CONFIG": "invalid_tool_arguments",
    "INVALID_CHART_SCOPE": "invalid_tool_arguments",
}


class AnalyticalToolData(AgentContract):
    status: Literal["ok", "partial", "unavailable"]
    operation: EvidenceOperation
    formula_id: str
    method: str
    method_version: str
    denominator: int | float | None
    calculation: Calculation | None = None
    chart_reference: ChartReference | None = None
    limitation: Literal["inline_result_limit", "evidence_storage_limit"] | None = None


def _scope(context):
    return {"project_id": context.project_id, "dataset_id": context.dataset_id, "version_id": context.version_id}


def _failure(call_id, code):
    return ToolExecutionResult(call_id=call_id, status="failed", error=AgentError(code=code))


class ToolExecutor:
    def __init__(self, storage, *, registry=ANALYTICAL_TOOLS):
        self._storage = storage
        self._registry = registry
        self._engine = AnalyticalEngine(storage)

    def execute(self, context: ExecutionContext, call: ToolCallRequest) -> ToolExecutionResult:
        try:
            context = ExecutionContext.model_validate(context)
        except ValidationError:
            return _failure(call.call_id, "tool_scope_unavailable")
        return self.execute_scoped(DatasetScope(**_scope(context)), call)

    def execute_scoped(self, dataset: DatasetScope, call: ToolCallRequest, *, selection=None) -> ToolExecutionResult:
        tool = self._registry.get(call.name)
        if tool is None:
            return _failure(call.call_id, "unknown_tool")
        try:
            call = ToolCallRequest.model_validate(call)
            arguments = tool.arguments.model_validate(call.arguments).model_dump()
            scope = DatasetScope.model_validate(dataset.model_dump()).model_dump()
            if tool.operation == "chart" and arguments["source"] is not None:
                arguments["source"].update(scope, filters=arguments["filters"])
            request = tool.request.model_validate({**arguments, **scope, "operation": tool.operation})
        except ValidationError:
            return _failure(call.call_id, "invalid_tool_arguments")
        try:
            if isinstance(request, (ProfileRequest, QualityRequest)):
                result = self._assess(request, selection)
            elif selection is None:
                result = self._engine.execute(request)
            else:
                result = self._engine.execute(request, selection=selection)
        except ImportValidationError as error:
            return _failure(call.call_id, _ERROR_CODES.get(error.code, "tool_error"))
        except Exception:
            # Provider-facing diagnostics never include exceptions, filesystem paths or raw values.
            return _failure(call.call_id, "tool_error")
        try:
            reference = EvidenceReference.from_analytics(result)
            if _scope(reference) != scope:
                return _failure(call.call_id, "evidence_unavailable")
            return self._publish(call.call_id, request, result, reference)
        except Exception:
            return _failure(call.call_id, "evidence_unavailable")

    def _assess(self, request, selection):
        version, frame, corrected = (load_selection(self._storage, request) if selection is None
                                     else selection.for_request(request))
        selected = select_rows(frame, request.filters)
        inputs = {
            "dataset_id": request.dataset_id, "version_id": request.version_id,
            "roles": corrected, "limits": self._storage.limits,
        }
        parameters = {}
        if isinstance(request, ProfileRequest):
            parameters["top_values"] = request.top_values
            values = profile_dataset(selected, top_values=request.top_values, **inputs)
            method = "dataset_profile"
        else:
            values = assess_data_quality(selected, **inputs)
            method = "dataset_quality_rules"
        warnings = [] if len(selected) else [
            AnalyticalWarning(code="NO_MATCHING_ROWS", message="No rows match the selected filters."),
        ]
        return build_result(Calculation(
            status="unavailable" if warnings else "ok", **_scope(request), version_sha256=version["sha256"],
            operation=request.operation, formula_id=method, method=method, input_columns=frame.columns.tolist(),
            filters=request.filters, parameters=parameters, units={}, values=values, observations={},
            input_rows=len(frame), selected_rows=len(selected), warnings=warnings,
        ))

    def _publish(self, call_id, request, result, reference):
        calculation = result.evidence.calculation
        summary = {
            "status": calculation.status, "operation": calculation.operation, "formula_id": calculation.formula_id,
            "method": calculation.method, "method_version": calculation.method_version,
            "denominator": calculation.denominator,
        }
        payload = result.model_dump_json()
        if len(payload.encode("utf-8")) > MAX_SNAPSHOT_BYTES:
            data = AnalyticalToolData(**summary, limitation="evidence_storage_limit")
            return ToolExecutionResult(call_id=call_id, status="completed", data=data.model_dump(mode="json"))
        data = AnalyticalToolData(**summary, calculation=calculation, chart_reference=result.chart_reference)
        if len(data.model_dump_json().encode("utf-8")) > MAX_INLINE_BYTES:
            data = AnalyticalToolData(**summary, limitation="inline_result_limit")
        reply = ToolExecutionResult(call_id=call_id, status="completed", data=data.model_dump(mode="json"),
                                    evidence=(reference,))
        snapshot_request = json.dumps({"origin": "agent_tool", "request": request.model_dump(mode="json")})
        with closing(self._storage.connect()) as db, write_transaction(db):
            analytical_results.insert(db, result, snapshot_request, payload)
        return reply

    def get_evidence(self, context: ExecutionContext, reference: EvidenceReference):
        """Retrieve a saved calculation only for its original trusted project/dataset/version."""
        try:
            context = ExecutionContext.model_validate(context)
        except ValueError:
            return None
        return self.get_scoped_evidence(DatasetScope(**_scope(context)), reference)

    def get_scoped_evidence(self, scope: DatasetScope, reference: EvidenceReference):
        try:
            scope = DatasetScope.model_validate(scope.model_dump())
            reference = EvidenceReference.model_validate(reference)
            if _scope(reference) != scope.model_dump():
                return None
            with closing(self._storage.connect()) as db:
                result = analytical_results.get_scoped_result(
                    db, scope.project_id, scope.dataset_id, scope.version_id, str(reference.result_id),
                )
            return result if result and EvidenceReference.from_analytics(result) == reference else None
        except (ValueError, sqlite3.Error, OSError):
            return None
