"""Local REST access to the analytical engine and saved result snapshots."""

from contextlib import closing
from dataclasses import fields
from threading import BoundedSemaphore
from typing import get_args
from uuid import UUID

from flask import Blueprint, request
from werkzeug.exceptions import RequestEntityTooLarge

from analytics.calendar import FREQUENCIES
from analytics.charts import DERIVED
from analytics.contracts import (
    MAX_SNAPSHOT_BYTES as MAX_RESULT_BYTES, Aggregation, ChartRequest, CorrelationRequest, Filter, GroupComparisonRequest,
    OutlierRequest, PeriodComparisonRequest, StatisticsRequest, TrendRequest, Operation,
)
from analytics.diagnostics import MAX_GROUPS
from analytics.engine import AnalyticalEngine, REQUEST
from analytics.kpis import DIMENSIONAL, INFERABLE, KPI_REGISTRY
from analytics.temporal import MAX_PERIODS
from api.dataset_contracts import Id, Pagination, Scope
from api.responses import local_action, not_found, ok, query_fields, register_errors
from database.migrations import write_transaction
from database.repositories import analytical_results, dataset_versions, projects
from services.import_validation import ImportValidationError


MAX_REQUEST_BYTES = 128_000
OPERATION_LABELS = {
    "statistics": "Descriptive statistics", "kpi": "Business KPI", "trend": "Trend analysis",
    "period_comparison": "Period comparison", "correlation": "Correlation",
    "group_comparison": "Group comparison", "outliers": "Outlier detection", "chart": "Chart data",
}


class ResultScope(Scope):
    dataset_id: Id | None = None
    version_id: Id | None = None


class ResultsQuery(Pagination, ResultScope):
    operation: Operation | None = None


def _choices(model, field):
    return list(get_args(model.model_fields[field].annotation))


def _maximum(model, field):
    return next(meta.max_length for meta in model.model_fields[field].metadata if hasattr(meta, "max_length"))


def analytics_api(storage, allowed_origins):
    api = Blueprint("analytics_api", __name__, url_prefix="/api/v1/analytics")
    engine = AnalyticalEngine(storage)
    permit = BoundedSemaphore(1)

    @api.before_request
    def enforce_boundary():
        if request.method == "POST":
            local_action(allowed_origins)
            request.max_content_length = MAX_REQUEST_BYTES

    register_errors(api, "Analytics", validation_code="INVALID_ANALYTICAL_REQUEST")

    @api.errorhandler(RequestEntityTooLarge)
    def oversized(_error):
        return ImportValidationError(
            "ANALYTICAL_REQUEST_LIMIT", "The analytical request exceeds the allowed size.", 413,
        ).response(), 413

    @api.get("/capabilities")
    def capabilities():
        return ok({
            "operations": [{"id": key, "name": label} for key, label in OPERATION_LABELS.items()],
            "aggregations": get_args(Aggregation), "time_grains": list(FREQUENCIES),
            "statistics_kinds": _choices(StatisticsRequest, "kind"),
            "comparison_modes": _choices(PeriodComparisonRequest, "mode"),
            "correlation_methods": _choices(CorrelationRequest, "method"),
            "outlier_methods": _choices(OutlierRequest, "method"),
            "filter_operators": _choices(Filter, "operator"),
            "chart_types": _choices(ChartRequest, "chart_type"),
            "chart_sources": {kind: model.model_fields["operation"].default for kind, (model, _) in DERIVED.items()},
            "limits": {
                "request_bytes": MAX_REQUEST_BYTES, "result_bytes": MAX_RESULT_BYTES,
                "time_buckets": MAX_PERIODS, "groups": MAX_GROUPS,
                "grouping_columns": _maximum(GroupComparisonRequest, "groups"),
                "correlation_columns": _maximum(CorrelationRequest, "columns"),
                "filters": _maximum(TrendRequest, "filters"),
                "statistics_columns": _maximum(StatisticsRequest, "columns"),
                "scatter_points": 500, "histogram_bins": 50, "outlier_samples": 100,
                "moving_window": {"min": 2, "max": 52}, "parallel_executions": 1,
            },
            "request_schema": REQUEST.json_schema(),
        })

    @api.get("/kpis")
    def registry():
        return ok([
            {
                **{field.name: getattr(definition, field.name) for field in fields(definition) if field.name != "calculate"},
                "dimensional_roles": sorted(set(definition.required_roles + definition.optional_roles) & DIMENSIONAL),
                "inferable_roles": sorted(set(definition.required_roles) & INFERABLE),
            }
            for definition in KPI_REGISTRY.values()
        ])

    @api.post("/execute")
    def execute():
        body = request.get_json()
        validated = REQUEST.validate_python(body)
        if not permit.acquire(blocking=False):
            raise ImportValidationError("ANALYTICS_BUSY", "An analytical execution is already running. Retry shortly.", 429)
        try:
            result = engine.execute(validated)
            payload = result.model_dump_json()
            if len(payload.encode("utf-8")) > MAX_RESULT_BYTES:
                raise ImportValidationError(
                    "ANALYTICAL_RESULT_LIMIT", "Select fewer columns, categories or periods.", 413,
                )
            with closing(storage.connect()) as db, write_transaction(db):
                analytical_results.insert(db, result, validated.model_dump_json(), payload)
                version = dataset_versions.get(db, validated.project_id, validated.dataset_id, validated.version_id)
            return ok({"result": result.model_dump(mode="json"), "request": validated.model_dump(mode="json"),
                        "version_number": version["version_number"]}, 201)
        finally:
            permit.release()

    @api.get("/results")
    def results():
        query = query_fields(ResultsQuery)
        with closing(storage.connect()) as db:
            if not projects.get(db, query.project_id):
                not_found("Project")
            if query.dataset_id:
                storage.get_dataset(query.project_id, query.dataset_id)
            if query.version_id:
                version = db.execute("""
                    SELECT v.dataset_id FROM dataset_versions v JOIN datasets d ON d.id = v.dataset_id
                    WHERE d.project_id = ? AND v.id = ?
                """, (query.project_id, query.version_id)).fetchone()
                if not version or (query.dataset_id and version["dataset_id"] != query.dataset_id):
                    not_found("Dataset version")
            items, total = analytical_results.page(db, query)
        return ok({"items": items, "total": total, "page": query.page, "page_size": query.page_size})

    @api.get("/results/<result_id>", defaults={"part": None})
    @api.get("/results/<result_id>/<any(evidence,chart):part>")
    def entry(result_id, part):
        scope = query_fields(ResultScope)
        try:
            result_id = str(UUID(result_id))
        except ValueError:
            raise ImportValidationError("INVALID_ANALYTICAL_REQUEST", "Supply a valid analytical result ID.") from None
        with closing(storage.connect()) as db:
            record = analytical_results.get(
                db, scope.project_id, str(result_id), dataset_id=scope.dataset_id, version_id=scope.version_id,
            )
        if record is None:
            not_found("Analytical result")
        if part == "evidence":
            return ok(record["result"]["evidence"])
        if part == "chart":
            result = record["result"]
            if result["chart_reference"] is None:
                not_found("Chart")
            return ok({"reference": result["chart_reference"],
                        "specification": result["evidence"]["calculation"]["values"]["chart"]})
        return ok(record)

    return api
