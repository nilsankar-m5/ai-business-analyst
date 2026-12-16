"""Trusted run scope, untrusted tool proposals and public agent result contracts."""

import json
from typing import Annotated, Literal
from uuid import UUID

from pydantic import ConfigDict, Field, JsonValue, StringConstraints, field_validator, model_validator

from ai.contracts import Contract, ErrorCode, FunctionName, ModelId, ProviderId
from ai.contracts import ToolDefinition as ProviderToolDefinition
from analytics.contracts import AnalyticalResult, Id


AgentErrorCode = Literal[
    "invalid_request", "authorization_required", "provider_error", "tool_error",
    "evidence_rejected", "internal_error", "limit_reached", "cancelled",
    "context_limit", "invalid_model_response", "unsupported_agent_capability", "repeated_tool",
    "unknown_tool", "invalid_tool_arguments", "tool_scope_unavailable", "tool_limit_reached", "evidence_unavailable",
]
TerminalStatus = Literal["completed", "failed", "limit_reached", "cancelled"]
_SHA256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
_ERROR_MESSAGES = {
    "invalid_request": "The analytical request is invalid.",
    "authorization_required": "Explicit cloud authorization is required.",
    "provider_error": "The model provider could not complete the request.",
    "tool_error": "The analytical tool could not complete the request.",
    "evidence_rejected": "The available evidence could not validate the response.",
    "internal_error": "The agent could not complete the request.",
    "limit_reached": "An execution limit was reached.",
    "cancelled": "The execution was marked cancelled.",
    "context_limit": "Required context exceeds the model budget.",
    "invalid_model_response": "The model did not return a valid analytical turn.",
    "unsupported_agent_capability": "Verified tool calling or structured output is required.",
    "repeated_tool": "This tool request already ran with the same arguments and scope.",
    "unknown_tool": "Select a registered analytical tool.",
    "invalid_tool_arguments": "The tool arguments are invalid or unsupported.",
    "tool_scope_unavailable": "The requested dataset version is unavailable in this project.",
    "tool_limit_reached": "An analytical tool resource limit was reached.",
    "evidence_unavailable": "The analytical evidence could not be verified or retrieved.",
}


class AgentContract(Contract):
    model_config = ConfigDict(revalidate_instances="always")


class AgentRequest(AgentContract):
    """User input only. The application assigns run scope and provider authorization."""

    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=16_000)]


class ExecutionContext(AgentContract):
    request_id: UUID
    project_id: Id
    dataset_id: Id
    version_id: Id
    conversation_id: UUID | None = None
    provider: ProviderId
    model: ModelId
    cloud_authorized: bool = False

    @model_validator(mode="after")
    def require_cloud_authorization(self):
        if self.provider == "openai" and not self.cloud_authorized:
            raise ValueError("An OpenAI execution requires explicit cloud authorization.")
        return self


class AgentError(AgentContract):
    code: AgentErrorCode
    message: str = ""
    provider_code: ErrorCode | None = None

    @model_validator(mode="before")
    @classmethod
    def use_public_message(cls, data):
        if isinstance(data, dict) and isinstance(data.get("code"), str):
            public = _ERROR_MESSAGES.get(data["code"])
            if public is not None:
                if "message" in data and data["message"] != public:
                    raise ValueError("Agent diagnostics accept only the normalized message.")
                return {**data, "message": public}
        return data

    @model_validator(mode="after")
    def check_provider_code(self):
        if self.provider_code is not None and self.code != "provider_error":
            raise ValueError("Provider error codes require a provider error.")
        return self


class ToolDefinition(ProviderToolDefinition, AgentContract):
    read_only: bool = True

    @field_validator("read_only")
    @classmethod
    def require_read_only(cls, value):
        if not value:
            raise ValueError("Analytical tools must be read-only.")
        return value


def _bounded_json(value):
    if value is None:
        return value
    try:
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (ValueError, RecursionError):
        raise ValueError("Use finite JSON and valid UTF-8.") from None
    if len(encoded) > 128_000:
        raise ValueError("Tool data exceeds the contract size limit.")
    return value


class ToolCallRequest(AgentContract):
    """A named proposal. Per-tool schema and allowlist validation belong to the executor."""

    call_id: UUID
    name: FunctionName
    arguments: dict[str, JsonValue]

    _validate_arguments = field_validator("arguments")(_bounded_json)


class EvidenceReference(AgentContract):
    evidence_id: UUID
    result_id: UUID
    project_id: Id
    dataset_id: Id
    version_id: Id
    version_sha256: _SHA256

    @classmethod
    def from_analytics(cls, result: AnalyticalResult):
        evidence = result.evidence
        if evidence.result_id != result.id:
            raise ValueError("Evidence does not identify the supplied analytical result.")
        calculation = evidence.calculation
        return cls(evidence_id=evidence.id, result_id=result.id, project_id=calculation.project_id,
                   dataset_id=calculation.dataset_id, version_id=calculation.version_id,
                   version_sha256=calculation.version_sha256)


class ToolExecutionResult(AgentContract):
    call_id: UUID
    status: Literal["completed", "failed"]
    data: dict[str, JsonValue] | None = None
    evidence: tuple[EvidenceReference, ...] = Field(default=(), max_length=100)
    error: AgentError | None = None

    _validate_data = field_validator("data")(_bounded_json)

    @model_validator(mode="after")
    def validate_outcome(self):
        if self.status == "failed" and (self.error is None or self.data is not None or self.evidence):
            raise ValueError("A failed tool returns a normalized error without result data or evidence.")
        if self.status == "completed" and self.error is not None:
            raise ValueError("A completed tool cannot carry an execution error.")
        return self


def validate_execution_error(status, error):
    if status == "failed" and (error is None or error.code in {"limit_reached", "context_limit", "cancelled"}):
        raise ValueError("Failed execution requires a failure error.")
    if status == "limit_reached" and (error is None or error.code not in {"limit_reached", "context_limit"}):
        raise ValueError("Limit termination requires a limit error.")
    if status == "cancelled" and error is not None and error.code != "cancelled":
        raise ValueError("Cancellation can only carry a cancellation error.")
    if status not in {"failed", "limit_reached", "cancelled"} and error is not None:
        raise ValueError("This execution status cannot carry an error.")


class AgentResponse(AgentContract):
    context: ExecutionContext
    status: TerminalStatus
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64_000)] | None = None
    evidence: tuple[EvidenceReference, ...] = Field(default=(), max_length=100)
    insufficient_evidence: bool = False
    error: AgentError | None = None

    @model_validator(mode="after")
    def validate_outcome(self):
        validate_execution_error(self.status, self.error)
        if self.status == "completed":
            if self.answer is None or (not self.evidence and not self.insufficient_evidence):
                raise ValueError("Completion requires an answer and evidence or an explicit evidence shortfall.")
        elif self.answer is not None or self.evidence or self.insufficient_evidence:
            raise ValueError("Only a completed response can publish answer content or evidence.")

        scope = self.context.project_id, self.context.dataset_id, self.context.version_id
        if any((ref.project_id, ref.dataset_id, ref.version_id) != scope for ref in self.evidence):
            raise ValueError("Evidence must match the trusted execution scope.")
        if len({ref.evidence_id for ref in self.evidence}) != len(self.evidence):
            raise ValueError("Evidence references must be unique.")
        if len({ref.version_sha256 for ref in self.evidence}) > 1:
            raise ValueError("Evidence for one version must share its integrity reference.")
        return self
