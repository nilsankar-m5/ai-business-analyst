"""Validated inputs and normalized outputs for the provider boundary."""

import ipaddress
import json
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, SecretStr, StringConstraints, field_validator, model_validator


ProviderId = Literal["ollama", "openai"]
Support = Literal["supported", "unsupported", "unknown"]
FinishReason = Literal["stop", "length", "tool_calls", "content_filter", "refusal", "cancelled", "unknown"]
ErrorCode = Literal[
    "provider_unavailable", "invalid_configuration", "authentication_failure", "permission_denied",
    "model_unavailable", "unsupported_capability", "invalid_request", "limit_exceeded", "rate_limited",
    "quota_restricted", "connection_timeout", "read_timeout", "interrupted_stream",
    "malformed_response", "internal_provider_failure",
]
ModelId = Annotated[str, StringConstraints(min_length=1, max_length=256, pattern=r"^[^\s\x00-\x1f\x7f]+$")]
FunctionName = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]
Count = Annotated[int, Field(ge=0)]
TimeoutSeconds = Annotated[float, Field(ge=0.1, le=120)]
MAX_REQUEST_BYTES = 128_000
MAX_OUTPUT_TOKENS = 16_384
MAX_RESPONSE_BYTES = 2_000_000


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, allow_inf_nan=False, hide_input_in_errors=True)


class ProviderConfig(Contract):
    connect_timeout: Annotated[float, Field(ge=0.1, le=10)] = 3.0
    read_timeout: TimeoutSeconds = 60.0


class OllamaConfig(ProviderConfig):
    endpoint: str = "http://localhost:11434"

    @field_validator("endpoint")
    @classmethod
    def validate_endpoint(cls, endpoint):
        match = re.fullmatch(r"http://(localhost|[0-9.]+|\[[A-Fa-f0-9:]+\])(?::([0-9]{1,5}))?/?", endpoint)
        if not match:
            raise ValueError("Use a plain HTTP loopback endpoint.")
        host, port = match.groups()
        try:
            # Use a numeric loopback destination even when configured with localhost.
            address = ipaddress.ip_address("127.0.0.1" if host == "localhost" else host.strip("[]"))
        except ValueError:
            raise ValueError("Use a valid loopback IP address.") from None
        if not address.is_loopback or (port is not None and not 1 <= int(port) <= 65535):
            raise ValueError("Use a valid loopback IP address and port.")
        authority = f"[{address}]" if address.version == 6 else str(address)
        return f"http://{authority}:{int(port) if port is not None else 11434}"

    model_config = ConfigDict(validate_default=True)


class OpenAIConfig(ProviderConfig):
    api_key: SecretStr = Field(exclude=True, repr=False)

    @field_validator("api_key")
    @classmethod
    def nonempty_key(cls, key):
        value = key.get_secret_value()
        if not re.fullmatch(r"[!-~]{1,1024}", value):
            raise ValueError("Supply a nonempty API credential without whitespace.")
        return key


class ProviderProblem(Contract):
    provider: ProviderId
    code: ErrorCode
    message: str
    retryable: bool = False
    status_code: Annotated[int, Field(ge=100, le=599)] | None = None


class ModelCapabilities(Contract):
    text_generation: Support = "unknown"
    conversational: Support = "unknown"
    streaming: Support = "unknown"
    structured_output: Support = "unknown"
    tool_calling: Support = "unknown"
    temperature: Support = "unknown"
    context_window: Annotated[int, Field(gt=0)] | None = None
    serving_context_window: Annotated[int, Field(gt=0)] | None = None
    max_output_tokens: Annotated[int, Field(gt=0)] | None = None
    reported_features: tuple[str, ...] = ()


class ModelMetadata(Contract):
    provider: ProviderId
    id: ModelId
    deployment: Literal["local", "remote", "unknown"] = "unknown"
    digest: str | None = None
    family: str | None = None
    parameter_size: str | None = None
    quantization: str | None = None
    owned_by: str | None = None
    created_unix: Count | None = None
    loaded: bool | None = None
    capabilities: ModelCapabilities = Field(default_factory=ModelCapabilities)


class ConnectionResult(Contract):
    provider: ProviderId
    connected: bool
    status: Literal["reachable", "models_available", "no_models", "no_compatible_models", "failed"]
    service_version: str | None = None
    installed_or_accessible_models: Count | None = None
    model_readiness: Literal["metadata_only", "none", "unknown"] = "unknown"
    warnings: tuple[str, ...] = ()
    error: ProviderProblem | None = None


class Message(Contract):
    role: Literal["system", "user", "assistant"]
    content: Annotated[str, StringConstraints(min_length=1, max_length=64_000)]


class ToolCall(Contract):
    id: str | None = None
    name: FunctionName
    arguments: str


class AssistantToolTurn(Contract):
    role: Literal["assistant"] = "assistant"
    content: Annotated[str, StringConstraints(max_length=64_000)] = ""
    calls: tuple[ToolCall, ...] = Field(min_length=1, max_length=16)


class ToolObservation(Contract):
    role: Literal["tool"] = "tool"
    name: FunctionName
    call_id: str | None
    content: Annotated[str, StringConstraints(min_length=1, max_length=64_000)]


def _object_schema(value):
    if value.get("type") != "object":
        raise ValueError("Use a JSON Schema with an object root.")
    return value


class StructuredOutput(Contract):
    model_config = ConfigDict(serialize_by_alias=True)

    name: FunctionName
    schema_definition: dict[str, JsonValue] = Field(alias="schema")
    strict: bool = True

    _validate_schema = field_validator("schema_definition")(_object_schema)


class ToolDefinition(Contract):
    name: FunctionName
    description: Annotated[str, StringConstraints(max_length=1024)] = ""
    parameters: dict[str, JsonValue]
    strict: bool = False

    _validate_schema = field_validator("parameters")(_object_schema)


class GenerationRequest(Contract):
    model: ModelId
    messages: tuple[Message | AssistantToolTurn | ToolObservation, ...] = Field(min_length=1, max_length=64)
    temperature: Annotated[float, Field(ge=0, le=2)] | None = None
    max_output_tokens: Annotated[int, Field(ge=1, le=MAX_OUTPUT_TOKENS)] = 512
    timeout: TimeoutSeconds = 60.0
    structured_output: StructuredOutput | None = None
    tools: tuple[ToolDefinition, ...] = Field(default=(), max_length=16)
    concise: bool = False

    @model_validator(mode="after")
    def validate_payload(self):
        if not any(message.role == "user" and message.content.strip() for message in self.messages):
            raise ValueError("Include a nonblank user message.")
        pending = []
        for message in self.messages:
            if isinstance(message, ToolObservation):
                if not pending or (message.name, message.call_id) != pending.pop(0):
                    raise ValueError("Tool observations must match outstanding calls in order.")
            elif pending:
                raise ValueError("Tool calls require observations before the next message.")
            elif isinstance(message, AssistantToolTurn):
                pending = [(call.name, call.id) for call in message.calls]
        if pending:
            raise ValueError("Tool calls require observations before generation.")
        if len({tool.name for tool in self.tools}) != len(self.tools):
            raise ValueError("Tool names must be unique.")
        try:
            size = len(json.dumps(self.model_dump(mode="json"), ensure_ascii=False, allow_nan=False).encode("utf-8"))
        except (ValueError, RecursionError):
            raise ValueError("Use finite JSON input and valid UTF-8 text.") from None
        if size > MAX_REQUEST_BYTES:
            raise ValueError("The combined generation request exceeds the input size limit.")
        return self


class TokenUsage(Contract):
    input_tokens: Count | None = None
    output_tokens: Count | None = None
    total_tokens: Count | None = None


class GenerationResponse(Contract):
    provider: ProviderId
    model: ModelId
    content: str = ""
    status: Literal["completed", "incomplete", "refused", "cancelled"]
    finish_reason: FinishReason
    usage: TokenUsage = Field(default_factory=TokenUsage)
    duration_seconds: Annotated[float, Field(ge=0)]
    tool_calls: tuple[ToolCall, ...] = ()
    refusal: str | None = None
    warnings: tuple[str, ...] = ()


class TextDelta(Contract):
    type: Literal["text_delta", "refusal_delta"]
    provider: ProviderId
    model: ModelId
    content: str


class StreamEnd(Contract):
    type: Literal["finished"] = "finished"
    response: GenerationResponse


StreamEvent = Annotated[TextDelta | StreamEnd, Field(discriminator="type")]
