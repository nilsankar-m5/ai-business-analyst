"""Versioned local conversation, execution and evidence endpoints."""

from contextlib import closing
import json
from typing import Annotated
from uuid import UUID

from flask import Blueprint, Response, request
from pydantic import Field, StringConstraints
from werkzeug.exceptions import RequestEntityTooLarge

from ai.agent.claim_validation import MetricEvidence
from ai.agent.contracts import AgentRequest, ExecutionContext
from ai.agent.memory import ConversationError, safe_text
from ai.agent.token_budget import TokenPolicy
from ai.contracts import Contract
from analytics.contracts import Id
from api.agent_jobs import AgentJob, AgentJobs
from api.responses import domain_error, local_action, not_found, ok, query_fields, register_errors
from services.import_validation import ImportValidationError


Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class ConversationCreate(Contract):
    dataset_id: Id
    title: Title


class ConversationTitle(Contract):
    title: Title


class Submission(Contract):
    request_id: UUID
    version_id: Id
    question: str
    allow_cloud: bool = False


class Resume(Contract):
    request_id: UUID
    allow_cloud: bool = False


class ConversationPage(Contract):
    limit: int = Field(default=30, ge=1, le=100, strict=False)
    offset: int = Field(default=0, ge=0, le=100_000, strict=False)
    dataset_id: Id | None = None


class MessagePage(Contract):
    limit: int = Field(default=30, ge=1, le=50, strict=False)
    before: int | None = Field(default=None, ge=1, strict=False)


def agent_api(service, allowed_origins, *, token_policy=TokenPolicy(reserved_output=1024), jobs=None):
    api = Blueprint("agent", __name__, url_prefix="/api/v1/agent/projects/<project>/conversations")
    memory, storage = service.memory, service.memory.storage
    jobs = jobs if jobs is not None else AgentJobs()
    register_errors(api, "Agent", validation_code="INVALID_AGENT_REQUEST")

    @api.before_request
    def enforce_boundary():
        if request.headers.get("Origin") and request.headers["Origin"] not in allowed_origins:
            reject("FORBIDDEN_ORIGIN", "This local origin is not authorized.", 403)
        if request.method in {"POST", "PATCH", "DELETE"}:
            local_action(allowed_origins)
            request.max_content_length = 80_000

    @api.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.errorhandler(RequestEntityTooLarge)
    def too_large(_):
        return domain_error(ImportValidationError("AGENT_REQUEST_LIMIT", "The request exceeds the allowed size.", 413))

    @api.errorhandler(ConversationError)
    def conversation_error(_):
        return domain_error(ImportValidationError("CONVERSATION_UNAVAILABLE", "The conversation or checkpoint is unavailable.", 404))

    def reject(code, text, status=409):
        raise ImportValidationError(code, text, status)

    def body(model):
        request.get_json()
        return model.model_validate_json(request.get_data())

    def record(project, conversation, execution):
        memory.get(project, conversation)
        with closing(storage.connect()) as db:
            return db.execute("""
                SELECT * FROM agent_executions WHERE project_id=? AND conversation_id=? AND id=?
            """, (project, str(conversation), str(execution))).fetchone()

    def lookup_job(project, conversation, execution):
        job = jobs.entries.get(execution)
        if job and (job.scope.project_id, job.scope.conversation_id) == (project, conversation):
            return job
        return None

    def scope(project, conversation, version, incoming):
        row = memory.get(project, conversation)
        selected = storage.get_version(project, row["dataset_id"], version)
        status = service.connection.status()
        model = status.selection.selected if status.selection else None
        if status.state != "connected" or not model:
            reject("AGENT_DISCONNECTED", "Connect an AI provider before asking a question.")
        if status.provider == "openai" and not incoming.allow_cloud:
            reject("CLOUD_AUTHORIZATION_REQUIRED", "Authorize this OpenAI request before sending business context.", 403)
        if model.capabilities.tool_calling != "supported" and model.capabilities.structured_output != "supported":
            reject("AGENT_MODEL_UNSUPPORTED", "The connected model has no verified analytical tool interface.")
        return ExecutionContext(request_id=incoming.request_id, conversation_id=conversation,
                                project_id=project, dataset_id=row["dataset_id"], version_id=selected["id"],
                                provider=status.provider, model=model.id, cloud_authorized=incoming.allow_cloud)

    def admit(project, conversation, incoming, *, version=None, previous=None, question=None):
        with jobs.lock:
            row = record(project, conversation, incoming.request_id)
            job = lookup_job(project, conversation, incoming.request_id)
            if row or job:
                if version and version != (job.scope.version_id if job else row["version_id"]):
                    reject("AGENT_DUPLICATE_SCOPE", "This request identifier already belongs to another version.")
                return ok({"id": str(incoming.request_id)}, 202)
            if incoming.request_id in jobs.entries or jobs.active():
                reject("AGENT_BUSY", "An analytical execution is already active.", 429)
            if previous:
                checkpoint_row, checkpoint = memory.get_checkpoint(project, conversation, previous)
                if checkpoint_row["status"] != "deferred":
                    reject("CHECKPOINT_UNAVAILABLE", "This checkpoint cannot be resumed.")
                version = checkpoint.context.version_id
            context = scope(project, conversation, version, incoming)
            options = {"token_policy": token_policy, "concise": True}
            if previous and (context.provider, context.model) != (checkpoint.context.provider, checkpoint.context.model):
                reject("CHECKPOINT_MODEL_CHANGED", "Reconnect the original provider and model before resuming.")
            job = AgentJob(context)

            def invoke(active):
                common = {**options, "on_activity": active.observe, "cancelled": active.cancel.is_set}
                if previous:
                    return service.resume(previous, context, **common)
                return service.run(question, context, **common)

            jobs.start(job, invoke)
            return ok({"id": str(context.request_id)}, 202)

    @api.post("")
    def create(project):
        payload = body(ConversationCreate)
        return ok(memory.create(project, payload.dataset_id, payload.title), 201)

    @api.get("")
    def listing(project):
        query = query_fields(ConversationPage)
        if query.dataset_id is None:
            return ok({"items": memory.list(project, limit=query.limit, offset=query.offset)})
        with closing(storage.connect()) as db:
            rows = db.execute("""
                SELECT * FROM conversations WHERE project_id=? AND dataset_id=?
                ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?
            """, (project, query.dataset_id, query.limit, query.offset)).fetchall()
        return ok({"items": [dict(row) for row in rows]})

    @api.get("/<uuid:conversation>")
    def get(project, conversation):
        return ok(memory.get(project, conversation))

    @api.patch("/<uuid:conversation>")
    def rename(project, conversation):
        memory.rename(project, conversation, body(ConversationTitle).title)
        return ok(memory.get(project, conversation))

    @api.delete("/<uuid:conversation>")
    def delete(project, conversation):
        with jobs.lock:
            if jobs.active(conversation):
                reject("AGENT_BUSY", "Wait for this execution to stop before deleting its conversation.")
            memory.delete(project, conversation)
            jobs.remove_conversation(conversation)
        return ok(None)

    @api.get("/<uuid:conversation>/messages")
    def messages(project, conversation):
        memory.get(project, conversation)
        query = query_fields(MessagePage)
        with closing(storage.connect()) as db:
            rows = db.execute("""
                SELECT m.id,m.sequence,m.role,m.status,m.content,m.version_id,m.execution_id,m.created_at
                FROM conversation_messages m WHERE m.conversation_id=? AND m.status IN ('submitted','validated')
                  AND (? IS NULL OR m.sequence<?) ORDER BY m.sequence DESC LIMIT ?
            """, (str(conversation), query.before, query.before, query.limit + 1)).fetchall()
        page = rows[:query.limit]
        return ok({"items": [dict(row) for row in reversed(page)],
                   "before": page[-1]["sequence"] if len(rows) > query.limit else None})

    @api.post("/<uuid:conversation>/executions")
    def submit(project, conversation):
        payload = body(Submission)
        question = AgentRequest(question=safe_text(payload.question))
        return admit(project, conversation, payload, version=payload.version_id, question=question)

    @api.post("/<uuid:conversation>/executions/<uuid:execution>/resume")
    def resume(project, conversation, execution):
        return admit(project, conversation, body(Resume), previous=execution)

    def execution_data(project, conversation, execution):
        row = record(project, conversation, execution)
        with jobs.lock:
            job = lookup_job(project, conversation, execution)
        if not row and not job:
            not_found("Execution")
        outcome = json.loads(row["outcome"] or "{}") if row else {}
        if job:
            status, cancelling = job.snapshot()
            provider, model = job.scope.provider, job.scope.model
            if status != "running" and not outcome:
                row = record(project, conversation, execution)
                outcome = json.loads(row["outcome"] or "{}") if row else {}
        else:
            status = "interrupted" if row["status"] == "running" else row["status"]
            cancelling = False
            provider, model = outcome.get("provider"), outcome.get("model")
        return {"id": str(execution), "status": status, "cancellation_requested": cancelling,
                "provider": provider, "model": model, "version_id": row["version_id"] if row else job.scope.version_id,
                "counters": outcome.get("counters"), "usage": outcome.get("usage"),
                "estimated_input_tokens": outcome.get("estimated_input_tokens"),
                "continuations": outcome.get("continuations", 0),
                "continuation_required": outcome.get("continuation_required", False),
                "error": outcome.get("error") or ({"code": "agent_execution_failed"} if status == "failed" else None)}, outcome

    @api.get("/<uuid:conversation>/executions/<uuid:execution>")
    def execution_status(project, conversation, execution):
        return ok(execution_data(project, conversation, execution)[0])

    @api.get("/<uuid:conversation>/executions/<uuid:execution>/events")
    def events(project, conversation, execution):
        memory.get(project, conversation)
        with jobs.lock:
            job = lookup_job(project, conversation, execution)
        if not job:
            not_found("Execution progress")
        return Response(job.stream(), mimetype="text/event-stream", headers={"X-Accel-Buffering": "no"})

    @api.post("/<uuid:conversation>/executions/<uuid:execution>/cancel")
    def cancel(project, conversation, execution):
        memory.get(project, conversation)
        with jobs.lock:
            job = lookup_job(project, conversation, execution)
            if not job:
                not_found("Active execution")
            job.stop()
        return ok({"cancellation_requested": job.snapshot()[1]}, 202)

    def report(project, conversation, execution):
        status, outcome = execution_data(project, conversation, execution)
        value = outcome.get("validation")
        if status["status"] != "completed" or not value:
            not_found("Validated response")
        return value, outcome["answer"], status

    @api.get("/<uuid:conversation>/executions/<uuid:execution>/response")
    def response(project, conversation, execution):
        value, answer, _ = report(project, conversation, execution)
        sections = []
        for section in value["sections"]:
            evidence = MetricEvidence.model_validate_json(json.dumps(section["evidence"]))
            sections.append({"category": section["category"], "text": section["text"], "metric_key": evidence.key,
                             "evidence_id": str(evidence.reference.evidence_id)})
        return ok({**value, "sections": sections, "answer": answer})

    @api.get("/<uuid:conversation>/executions/<uuid:execution>/evidence/<key>")
    def evidence(project, conversation, execution, key):
        value, _, status = report(project, conversation, execution)
        row = memory.get(project, conversation)
        for section in value["sections"]:
            item = MetricEvidence.model_validate_json(json.dumps(section["evidence"]))
            if item.key != key:
                continue
            ctx = ExecutionContext(request_id=execution, conversation_id=conversation, project_id=project,
                                   dataset_id=row["dataset_id"], version_id=status["version_id"],
                                   provider=status["provider"], model=status["model"],
                                   cloud_authorized=status["provider"] == "openai")
            resolved = service.validator.catalog(ctx, (item.reference,), (key,)).get(key)
            if resolved is None:
                break
            detail = resolved.model_dump(mode="json")
            if len(json.dumps(detail, ensure_ascii=False).encode()) > 48_000:
                detail.pop("dimensions")
                detail["dimensions_limited"] = True
            if len(json.dumps(detail, ensure_ascii=False).encode()) > 48_000:
                reject("EVIDENCE_LIMIT", "This evidence record exceeds the display limit.", 422)
            return ok(detail)
        not_found("Evidence")

    @api.get("/<uuid:conversation>/executions/<uuid:execution>/checkpoint")
    def checkpoint(project, conversation, execution):
        row, value = memory.get_checkpoint(project, conversation, execution)
        current = service.connection.status()
        model = current.selection.selected if current.selection else None
        available = (row["status"] == "deferred" and current.state == "connected" and model is not None
                     and (current.provider, model.id) == (value.context.provider, value.context.model))
        return ok({"status": row["status"], "resume_available": available, "reason": value.reason,
                   "version_id": value.context.version_id, "provider": value.context.provider,
                   "model": value.context.model, "created_at": row["created_at"], "continuations": value.continuations})

    return api
