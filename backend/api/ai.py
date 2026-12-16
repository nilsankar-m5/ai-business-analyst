"""Local provider configuration and bounded synthetic diagnostic endpoints."""

from contextlib import closing
from threading import BoundedSemaphore
from uuid import uuid4

from flask import Blueprint, Response, request
from pydantic import Field, SecretStr, ValidationError
from werkzeug.exceptions import RequestEntityTooLarge

from ai.connection import CloudAuthorizationRequired, ConnectionError
from ai.contracts import Contract, Message, ProviderId
from ai.credentials import CredentialError
from ai.exceptions import ProviderError
from api.responses import local_action, ok, register_errors
from api.sse import diagnostic_events
from services.import_validation import ImportValidationError


_DIAGNOSTIC = (Message(role="user", content="Reply with only the word READY."),)
_MAX_BODY = 4096


class ConfigUpdate(Contract):
    provider: ProviderId
    endpoint: str | None = Field(default=None, max_length=256)
    remember_openai: bool | None = None
    persist: bool = True


class CredentialUpdate(Contract):
    api_key: SecretStr = Field(exclude=True, repr=False)
    remember: bool | None = None


class Diagnostic(Contract):
    allow_cloud: bool = False
    max_output_tokens: int = Field(default=48, ge=16, le=96)

    def options(self):
        return {"allow_cloud": self.allow_cloud, "max_output_tokens": self.max_output_tokens, "timeout": 60.0}


def _status(manager):
    state = manager.status()
    return {
        **state.model_dump(mode="json", exclude={"catalogue"}),
        "configured_provider": state.provider,
        "active_provider": state.provider if state.state == "connected" else None,
        "model_count": len(state.catalogue),
    }


def ai_api(manager, allowed_origins):
    api = Blueprint("ai_connection", __name__, url_prefix="/api/v1/ai")
    diagnostic_slot = BoundedSemaphore(1)
    register_errors(api, "AI connection", validation_code="INVALID_AI_REQUEST")

    @api.before_request
    def enforce_boundary():
        if request.method in {"POST", "PUT", "DELETE"}:
            local_action(allowed_origins)
            request.max_content_length = _MAX_BODY

    @api.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.errorhandler(RequestEntityTooLarge)
    def body_limit(_):
        return ImportValidationError("AI_REQUEST_LIMIT", "The AI request exceeds the allowed size.", 413).response(), 413

    @api.errorhandler(ValidationError)
    def invalid_fields(error):
        issues = error.errors(include_input=False, include_context=False, include_url=False)
        endpoint = any(item["loc"] in {("endpoint",), ("ollama", "endpoint")} for item in issues)
        message = "Enter a valid loopback endpoint for Ollama." if endpoint else "Check the AI request fields."
        return ImportValidationError("INVALID_AI_REQUEST", message).response(), 422

    @api.errorhandler(CloudAuthorizationRequired)
    def cloud_denied(error):
        return ImportValidationError("CLOUD_AUTHORIZATION_REQUIRED", str(error), 403).response(), 403

    @api.errorhandler(ConnectionError)
    def connection_error(error):
        return ImportValidationError("AI_CONNECTION_STATE", str(error), 409).response(), 409

    @api.errorhandler(CredentialError)
    def credential_error(error):
        return ImportValidationError("AI_CREDENTIAL", str(error), 422).response(), 422

    @api.errorhandler(ProviderError)
    def provider_error(error):
        problem = error.problem
        status = {
            "authentication_failure": 401, "permission_denied": 403, "model_unavailable": 409,
            "invalid_request": 422, "invalid_configuration": 422, "unsupported_capability": 422,
            "limit_exceeded": 422, "rate_limited": 429, "quota_restricted": 429,
            "connection_timeout": 504, "read_timeout": 504,
        }.get(problem.code, 502)
        return ImportValidationError(problem.code, problem.message, status, retryable=problem.retryable).response(), status

    @api.get("/providers")
    def providers():
        return ok([
            {"id": "ollama", "name": "Ollama", "inference": "local", "default_endpoint": "http://localhost:11434"},
            {"id": "openai", "name": "OpenAI", "inference": "cloud"},
        ])

    @api.get("/configuration")
    def configuration():
        return ok(manager.settings().model_dump(mode="json"))

    @api.put("/configuration")
    def update_configuration():
        payload = ConfigUpdate.model_validate(request.get_json())
        if payload.provider != "ollama" and payload.endpoint is not None:
            raise ImportValidationError("INVALID_AI_REQUEST", "Only Ollama accepts a custom endpoint.")
        if payload.provider != "openai" and payload.remember_openai is not None:
            raise ImportValidationError("INVALID_AI_REQUEST", "Only OpenAI uses a credential preference.")
        manager.configure_provider(payload.provider, endpoint=payload.endpoint,
                                   remember_openai=payload.remember_openai, save=payload.persist)
        return ok(manager.settings().model_dump(mode="json"))

    @api.get("/status")
    def status():
        return ok(_status(manager))

    @api.post("/test")
    def test():
        manager.test_connection()
        return ok(_status(manager))

    @api.post("/connect")
    def connect():
        manager.connect()
        return ok(_status(manager))

    @api.post("/disconnect")
    def disconnect():
        manager.disconnect()
        return ok(_status(manager))

    @api.get("/models")
    def models():
        return ok([item.model_dump(mode="json") for item in manager.status().catalogue])

    @api.post("/models/refresh")
    def refresh():
        manager.refresh_catalogue()
        return ok(_status(manager))

    @api.get("/selection")
    def selection():
        choice = manager.status().selection
        return ok(choice.model_dump(mode="json") if choice else None)

    @api.get("/credential")
    def credential():
        return ok(manager.credential_status().model_dump(mode="json"))

    @api.put("/credential")
    def replace():
        payload = CredentialUpdate.model_validate(request.get_json())
        return ok(manager.set_credential(payload.api_key, remember=payload.remember).model_dump(mode="json"))

    @api.delete("/credential")
    def remove():
        return ok(manager.remove_credential().model_dump(mode="json"))

    def authorize(payload):
        if manager.status().provider == "openai" and not payload.allow_cloud:
            raise ImportValidationError("CLOUD_AUTHORIZATION_REQUIRED", "Authorize this OpenAI diagnostic explicitly.", 403)
        if not diagnostic_slot.acquire(blocking=False):
            raise ImportValidationError("AI_DIAGNOSTIC_BUSY", "Another diagnostic is still running.", 429)

    @api.post("/diagnostics")
    def run_diagnostic():
        payload = Diagnostic.model_validate(request.get_json())
        authorize(payload)
        try:
            result = manager.generate(_DIAGNOSTIC, **payload.options())
            return ok({"request_id": uuid4().hex, "response": result.model_dump(mode="json", exclude={"tool_calls"})})
        finally:
            diagnostic_slot.release()

    @api.post("/diagnostics/stream")
    def stream_diagnostic():
        payload = Diagnostic.model_validate(request.get_json())
        authorize(payload)
        source = manager.prepared_stream(_DIAGNOSTIC, **payload.options())
        released = False

        def release():
            nonlocal released
            if not released:
                released = True
                try:
                    source.close()
                finally:
                    diagnostic_slot.release()

        try:
            provider, model = next(source)
            response = Response(diagnostic_events(uuid4().hex, provider, model, source, release),
                                mimetype="text/event-stream", headers={"X-Accel-Buffering": "no"})
            response.call_on_close(release)
            return response
        except BaseException:
            release()
            raise

    return api
