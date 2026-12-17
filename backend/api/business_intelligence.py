"""Versioned local access to scoped BI reports and evidence."""

from contextlib import closing, nullcontext
import json
from threading import BoundedSemaphore
from typing import get_args
from uuid import uuid4

from flask import Blueprint, request
from pydantic import Field
from werkzeug.exceptions import RequestEntityTooLarge

from ai.agent.contracts import ExecutionContext
from analytics.bi_contracts import BIRequest, Module
from analytics.contracts import DatasetScope
from api.responses import domain_error, local_action, not_found, ok, query_fields, register_errors
from database.repositories import business_intelligence
from services.import_validation import ImportValidationError


class Generation(BIRequest):
    allow_cloud: bool = False


class ResultPage(DatasetScope):
    module: Module
    limit: int = Field(default=20, ge=1, le=50, strict=False)
    offset: int = Field(default=0, ge=0, le=100000, strict=False)


def bi_api(service, manager, jobs, allowed_origins):
    api = Blueprint("business_intelligence", __name__, url_prefix="/api/v1/bi")
    slot = BoundedSemaphore(1)
    register_errors(api, "Business intelligence", validation_code="INVALID_BI_REQUEST")

    @api.before_request
    def boundary():
        origin = request.headers.get("Origin")
        if origin and origin not in allowed_origins:
            raise ImportValidationError("FORBIDDEN_ORIGIN", "This local origin is not authorized.", 403)
        if request.method == "POST":
            local_action(allowed_origins)
            request.max_content_length = 65536

    @api.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.errorhandler(RequestEntityTooLarge)
    def oversized(_):
        return domain_error(ImportValidationError("BI_REQUEST_LIMIT", "The BI request exceeds the allowed size.", 413))

    @api.get("/capabilities")
    def capabilities():
        requirements = {
            "root_cause": ["A change diagnosis requires a date column and two comparison periods."],
            "risk_assessment": ["Deterioration classification requires metric direction and a relative threshold.",
                                "Concentration requires a comparable additive metric and groups."],
            "opportunity_discovery": ["Benchmarking requires comparable groups and metric direction.",
                                      "A scenario requires a gap-closure fraction."],
        }
        return ok({"modules": [{"id": module, "inputs": inputs, "requirements": requirements.get(module, [])}
                               for module, inputs in zip(get_args(Module), (
            ["metrics", "date_column", "group_column", "period", "baseline", "comparison"],
            ["metrics", "date_column", "group_column", "baseline", "comparison", "factor_columns"],
            ["metrics", "date_column", "group_column", "direction", "risk_thresholds", "baseline", "comparison"],
            ["metrics", "group_column", "direction", "scenario_fraction"],
        ), strict=True)], "request_schema": Generation.model_json_schema(), "deterministic_without_ai": True,
            "page_limit": 50, "evidence_display_bytes": 48000})

    @api.post("/results")
    def generate():
        scope = query_fields(DatasetScope)
        request.get_json()
        incoming = Generation.model_validate_json(request.get_data())
        options = BIRequest.model_validate(incoming.model_dump(exclude={"allow_cloud"}))
        version = service.storage.get_version(scope.project_id, scope.dataset_id, scope.version_id)
        scope = DatasetScope(project_id=scope.project_id, dataset_id=scope.dataset_id, version_id=version["id"])
        context = None
        if options.interpret:
            state = manager.status()
            model = state.selection.selected if state.selection else None
            if state.state == "connected" and model:
                if state.provider == "openai" and not incoming.allow_cloud:
                    raise ImportValidationError("CLOUD_AUTHORIZATION_REQUIRED", "Authorize this OpenAI interpretation before sending business data.", 403)
                context = ExecutionContext(request_id=uuid4(), **scope.model_dump(), provider=state.provider,
                                           model=model.id, cloud_authorized=incoming.allow_cloud)
        if not slot.acquire(blocking=False):
            raise ImportValidationError("BI_BUSY", "An intelligence calculation is active. Retry shortly.", 429)
        try:
            with jobs.reserve() if context else nullcontext(True) as admitted:
                if not admitted:
                    raise ImportValidationError("AGENT_BUSY", "An agent execution is active. Retry shortly.", 429)
                result = service.generate(scope, options, ai_context=context)
                return ok(result.model_dump(mode="json"), 201)
        finally:
            slot.release()

    @api.get("/results")
    def listing():
        query = query_fields(ResultPage)
        scope = DatasetScope.model_validate(query.model_dump(include=set(DatasetScope.model_fields)))
        service.storage.get_version(scope.project_id, scope.dataset_id, scope.version_id)
        with closing(service.storage.connect()) as db:
            rows = business_intelligence.page(db, scope, query.module, query.limit + 1, query.offset)
        return ok({"items": [dict(row) for row in rows[:query.limit]],
                   "next_offset": query.offset + query.limit if len(rows) > query.limit else None})

    def load(scope, result_id):
        report = service.get(scope, result_id)
        if report is None:
            not_found("Intelligence result")
        return report

    @api.get("/results/<uuid:result_id>")
    def result(result_id):
        return ok(load(query_fields(DatasetScope), result_id).model_dump(mode="json"))

    @api.get("/results/<uuid:result_id>/evidence/<uuid:evidence_id>")
    def evidence(result_id, evidence_id):
        scope = query_fields(DatasetScope)
        report = load(scope, result_id)
        reference = next((item.reference for item in report.evidence if item.reference.evidence_id == evidence_id), None)
        snapshot = service.executor.get_scoped_evidence(scope, reference) if reference else None
        if snapshot is None:
            not_found("Supporting evidence")
        item = snapshot.evidence.model_dump(mode="json")
        if len(json.dumps(item, ensure_ascii=False).encode("utf-8")) > 48000:
            item["calculation"]["values"] = {}
            item["values_limited"] = True
        if len(json.dumps(item, ensure_ascii=False).encode("utf-8")) > 48000:
            raise ImportValidationError("BI_EVIDENCE_LIMIT", "The evidence metadata exceeds the display limit.", 422)
        return ok(item)

    return api
