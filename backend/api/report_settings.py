"""Versioned local endpoints for executive reports and application settings."""

from threading import BoundedSemaphore
from typing import Literal
from uuid import UUID

from flask import Blueprint, Response, request
from pydantic import Field, field_validator
from werkzeug.exceptions import RequestEntityTooLarge

from analytics.contracts import Contract, DatasetScope
from api.responses import domain_error, local_action, not_found, ok, query_fields, register_errors
from services.application_reset import Operation
from services.application_settings import ExportFormat, PreferenceUpdate, SettingsError, application_identity, privacy_information
from services.import_validation import ImportValidationError
from services.managed_storage import StorageError
from services.report_contracts import ReportRequest, SECTION_TITLES


class ReportPage(DatasetScope):
    limit: int = Field(default=20, ge=1, le=50, strict=False)
    offset: int = Field(default=0, ge=0, le=100000, strict=False)


class ReportExport(DatasetScope):
    format: ExportFormat | None = None


class Confirmation(Contract):
    confirmed: bool

    @field_validator("confirmed")
    @classmethod
    def explicitly_confirmed(cls, value):
        if not value:
            raise ValueError("Explicit confirmation is required.")
        return value


class CacheConfirmation(Confirmation):
    confirmation_id: UUID


class ResetPreview(Contract):
    operation: Operation


class ResetConfirmation(ResetPreview):
    confirmation_id: UUID
    phrase: Literal["RESET"]


def body(contract):
    request.get_json()
    return contract.model_validate_json(request.get_data())


def dataset_scope(query):
    return DatasetScope.model_validate(query.model_dump(include=set(DatasetScope.model_fields)))


def local_blueprint(name, origins):
    api = Blueprint(name, __name__, url_prefix=f"/api/v1/{name}")
    register_errors(api, name.capitalize())

    @api.before_request
    def boundary():
        origin = request.headers.get("Origin")
        if origin and origin not in origins:
            raise ImportValidationError("FORBIDDEN_ORIGIN", "This local origin is not authorized.", 403)
        if request.method in {"POST", "PATCH", "DELETE"}:
            local_action(origins)
            request.max_content_length = 16384

    @api.after_request
    def private(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @api.errorhandler(RequestEntityTooLarge)
    def oversized(_):
        return domain_error(ImportValidationError("REQUEST_LIMIT", "The request exceeds the allowed size.", 413))

    return api


def reports_api(service, origins):
    api = local_blueprint("reports", origins)
    slot = BoundedSemaphore(1)

    @api.get("/capabilities")
    def capabilities():
        return ok({"sections": [{"id": identifier, "title": title} for identifier, title in SECTION_TITLES.items()]})

    @api.get("")
    def listing():
        query = query_fields(ReportPage)
        rows = service.list(dataset_scope(query), limit=query.limit + 1, offset=query.offset)
        return ok({"items": rows[:query.limit], "next_offset": query.offset + query.limit if len(rows) > query.limit else None})

    @api.post("")
    def create():
        scope, options = query_fields(DatasetScope), body(ReportRequest)
        if not slot.acquire(blocking=False):
            raise ImportValidationError("REPORT_BUSY", "A report is being generated. Retry shortly.", 429)
        try:
            return ok(service.create(scope, options).model_dump(mode="json"), 201)
        finally:
            slot.release()

    @api.get("/<uuid:report_id>")
    def retrieve(report_id):
        report = service.get(query_fields(DatasetScope), report_id)
        if report is None:
            not_found("Report")
        return ok(report.model_dump(mode="json"))

    @api.delete("/<uuid:report_id>")
    def delete(report_id):
        scope = query_fields(DatasetScope)
        body(Confirmation)
        if not service.delete(scope, report_id):
            not_found("Report")
        return ok({"deleted": True})

    @api.get("/<uuid:report_id>/evidence/<uuid:evidence_id>")
    def evidence(report_id, evidence_id):
        result = service.get_evidence(query_fields(DatasetScope), report_id, evidence_id)
        if result is None:
            not_found("Report evidence")
        return ok(result.model_dump(mode="json"))

    @api.get("/<uuid:report_id>/export")
    def export(report_id):
        query = query_fields(ReportExport)
        result = service.export(dataset_scope(query), report_id, query.format)
        response = Response(result.content, content_type=result.content_type)
        response.headers.set("Content-Disposition", "attachment", filename=result.filename)
        return response

    return api


def settings_api(preferences, storage, origins, *, reset=None):
    api = local_blueprint("settings", origins)

    @api.errorhandler(SettingsError)
    @api.errorhandler(StorageError)
    def invalid_settings(error):
        return domain_error(ImportValidationError("INVALID_SETTINGS", str(error), 422))

    def preference_response(value):
        return ok({"preferences": value.model_dump(mode="json"), "upload_ceiling_bytes": preferences.upload_ceiling})

    @api.get("/preferences")
    def retrieve():
        return preference_response(preferences.get())

    @api.patch("/preferences")
    def update():
        return preference_response(preferences.update(body(PreferenceUpdate)))

    @api.get("/storage")
    def overview():
        return ok(storage.overview().model_dump(mode="json"))

    @api.post("/storage/cache/preview")
    def preview():
        body(Contract)
        return ok(storage.preview_cleanup().model_dump(mode="json"))

    @api.post("/storage/cache/cleanup")
    def cleanup():
        confirmation = body(CacheConfirmation)
        return ok(storage.cleanup(confirmation.confirmation_id, confirmed=confirmation.confirmed).model_dump(mode="json"))

    if reset is not None:
        @api.get("/reset")
        def reset_status():
            return ok(reset.status())

        @api.post("/reset/preview")
        def reset_preview():
            return ok(reset.preview(body(ResetPreview).operation))

        @api.post("/reset/execute")
        def reset_execute():
            confirmation = body(ResetConfirmation)
            return ok(reset.execute(confirmation.operation, confirmation.confirmation_id))

    @api.get("/privacy")
    def privacy():
        return ok(privacy_information().model_dump(mode="json"))

    @api.get("/about")
    def about():
        return ok(application_identity().model_dump(mode="json"))

    return api
