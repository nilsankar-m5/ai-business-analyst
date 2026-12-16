"""Provider contracts and transport behavior without credentials or external traffic."""

from contextlib import closing
from dataclasses import dataclass
import json

import httpx2
import openai
import pytest
import requests
from pydantic import TypeAdapter, ValidationError

from ai.contracts import (GenerationRequest, GenerationResponse, Message, OllamaConfig, OpenAIConfig,
                          StreamEvent, StructuredOutput, ToolDefinition)
from ai.exceptions import ProviderError
from ai.providers.base import Provider
from ai.providers.ollama_provider import OllamaProvider
from ai.providers.openai_provider import OpenAIProvider


SECRET = "synthetic_test_credential"
SENSITIVE = "sensitive test fixture that must stay hidden"
SCHEMA = {"type": "object", "properties": {"answer": {"type": "string"}}, "required": ["answer"],
          "additionalProperties": False}
MESSAGES = (Message(role="system", content="Answer tersely."), Message(role="user", content="Say ready."),
            Message(role="assistant", content="What case?"), Message(role="user", content="Uppercase."))


def generation(**kwargs):
    return GenerationRequest(**{"model": "fixture:model", "messages": MESSAGES, "max_output_tokens": 32, **kwargs})


def assert_error(code, function):
    with pytest.raises(ProviderError) as failure:
        function()
    assert failure.value.problem.code == code
    for private in (SECRET, SENSITIVE):
        assert private not in str(failure.value)
        assert private not in failure.value.problem.model_dump_json()
    return failure.value.problem


@pytest.mark.parametrize("endpoint", [
    "https://localhost:11434", "http://example.com", "http://192.168.0.5", "http://127.0.0.1.nip.io",
    "http://user:password@127.0.0.1", "http://127.0.0.1/api", "http://localhost:65536", "http://localhost:0",
    "http://localhost:11434?x=y", "http://127.0.0.1#fragment", "http://[::ffff:127.0.0.1]",
    "http://127.0.0.1\n", "http://127.0.0.1%2f", "http://[fe80::1%25eth0]:11434",
])
def test_ollama_endpoint_policy(endpoint):
    with pytest.raises(ValidationError, match="loopback"):
        OllamaConfig(endpoint=endpoint)


def test_contracts_configuration_and_limits():
    assert OllamaConfig().endpoint == "http://127.0.0.1:11434"
    assert OllamaConfig(endpoint="http://[::1]:9000/").endpoint == "http://[::1]:9000"
    assert OllamaConfig(endpoint="http://127.5.0.2").endpoint == "http://127.5.0.2:11434"
    config = OpenAIConfig(api_key=SECRET)
    assert SECRET not in repr(config) and "api_key" not in config.model_dump()
    for bad in ("", "a b", "key\r\n", "key\x7f"):
        with pytest.raises(ValidationError):
            OpenAIConfig(api_key=bad)
    with pytest.raises(ValidationError):
        generation(max_output_tokens=0)
    with pytest.raises(ValidationError):
        generation(temperature=float("nan"))
    with pytest.raises(ValidationError):
        generation(messages=(Message(role="system", content="No user."),))
    with pytest.raises(ValidationError, match="input size limit"):
        generation(messages=(Message(role="user", content="é" * 64_000), Message(role="user", content="Extra.")))
    with pytest.raises(ValidationError):
        ToolDefinition(name="invalid name", parameters={})
    with pytest.raises(ValidationError):
        StructuredOutput(name="answer", schema={"type": "array"})
    with pytest.raises(ValidationError, match="unique"):
        tool = ToolDefinition(name="lookup", parameters=SCHEMA)
        generation(tools=(tool, tool))
    request = generation(structured_output=StructuredOutput(name="answer", schema=SCHEMA))
    assert GenerationRequest.model_validate_json(request.model_dump_json()) == request


@dataclass
class Reply:
    status_code: int = 200
    blocks: tuple[bytes, ...] = ()
    failure: Exception | None = None
    closed: bool = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.closed = True

    def iter_content(self, chunk_size):
        assert chunk_size > 0
        yield from self.blocks
        if self.failure:
            raise self.failure


def local(data=None, *, status=200):
    return Reply(status, (json.dumps(data).encode(),))


class LocalSession:
    def __init__(self):
        self.trust_env = True
        self.calls = []
        self.sequence = []
        self.closed = False

    def request(self, method, url, **fields):
        assert url.startswith("http://127.0.0.1:11434/")
        assert fields["allow_redirects"] is False and self.trust_env is False
        assert 0 < fields["timeout"][0] <= 3 and 0 < fields["timeout"][1] <= 60
        self.calls.append((method, url.split("/api/")[1], fields["json"]))
        answer = self.sequence.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def close(self):
        self.closed = True


@pytest.fixture
def ollama(monkeypatch):
    session = LocalSession()
    monkeypatch.setattr(requests, "Session", lambda: session)
    with OllamaProvider() as provider:
        yield provider, session
    assert session.closed and not session.sequence


SHOW = {
    "details": {"family": "synthetic", "parameter_size": "1B", "quantization_level": "Q4"},
    "model_info": {"general.architecture": "synthetic", "synthetic.context_length": 2048, "other.context_length": 999},
    "capabilities": ["completion", "tools"],
}
TAGS = {"models": [{"model": "fixture:model", "digest": "synthetic-digest", "details": SHOW["details"]}]}


def ollama_chat(text="", *, done=True, reason="stop", **extra):
    return {"model": "fixture:model", "message": {"role": "assistant", "content": text}, "done": done,
            "done_reason": reason, **extra}


def test_ollama_discovery_and_metadata_readiness(ollama):
    provider, session = ollama
    session.sequence = [local(TAGS), local({"version": "fixture-version"}), local(SHOW), local(TAGS), local(SHOW)]
    health = provider.test_connection()
    assert health.connected and health.status == "models_available" and health.model_readiness == "metadata_only"
    assert health.service_version == "fixture-version"
    model, = provider.list_models()
    assert model.digest == "synthetic-digest" and model.capabilities.text_generation == "unknown"
    shown = provider.get_model(model.id)
    assert shown.family == "synthetic" and shown.quantization == "Q4" and shown.parameter_size == "1B"
    assert shown.capabilities.context_window == 2048 and shown.capabilities.max_output_tokens is None
    assert shown.capabilities.streaming == "supported" and shown.capabilities.structured_output == "unknown"
    assert [call[1] for call in session.calls] == ["tags", "version", "show", "tags", "show"]
    assert isinstance(provider, Provider)


def test_ollama_concise_generation_survives_request_validation(ollama):
    provider, session = ollama
    thinking = {**SHOW, "capabilities": [*SHOW["capabilities"], "thinking"]}
    session.sequence = [local(thinking), local(ollama_chat("READY")), local(SHOW), local(ollama_chat("READY"))]
    provider.generate(generation(concise=True, max_output_tokens=1024))
    provider.generate(generation(concise=True, max_output_tokens=1024))
    first, second = [payload for _, endpoint, payload in session.calls if endpoint == "chat"]
    assert first["think"] is False and first["options"]["num_predict"] == 1024
    assert "think" not in second


def test_ollama_no_models_embedding_and_network(ollama):
    provider, session = ollama
    session.sequence = [
        local({"models": []}), local(None, status=404), local(TAGS), local({"version": "1"}),
        local({"capabilities": ["embedding"]}), requests.exceptions.ConnectionError(SENSITIVE),
    ]
    empty = provider.test_connection()
    assert empty.connected and empty.status == "no_models" and empty.service_version is None
    embedding = provider.test_connection()
    assert embedding.connected and embedding.status == "no_compatible_models"
    failed = provider.test_connection()
    assert not failed.connected and failed.error.code == "provider_unavailable"


def test_ollama_generation_parameters_usage_and_tools(ollama):
    provider, session = ollama
    expected = ollama_chat("READY", prompt_eval_count=0, eval_count=2)
    expected["message"]["tool_calls"] = [{"function": {"name": "lookup", "arguments": {"answer": "READY"}}}]
    response = local(expected)
    session.sequence = [local(SHOW), response]
    request = generation(temperature=0.2, structured_output=StructuredOutput(name="answer", schema=SCHEMA),
                         tools=(ToolDefinition(name="lookup", parameters=SCHEMA),))
    result = provider.generate(request)
    assert response.closed and result.content == "READY" and result.finish_reason == "tool_calls"
    assert result.usage.model_dump() == {"input_tokens": 0, "output_tokens": 2, "total_tokens": 2}
    assert result.tool_calls[0].id is None and json.loads(result.tool_calls[0].arguments) == {"answer": "READY"}
    assert GenerationResponse.model_validate_json(result.model_dump_json()) == result
    _, path, sent = session.calls[-1]
    assert path == "chat" and sent["options"] == {"num_predict": 32, "temperature": 0.2}
    assert sent["format"] == SCHEMA and sent["tools"][0]["function"]["name"] == "lookup"
    assert sent["messages"] == [message.model_dump() for message in MESSAGES] and sent["stream"] is False


def test_ollama_streaming_terminal_and_early_close(ollama):
    provider, session = ollama
    data = "\n".join(json.dumps(row, ensure_ascii=False) for row in [
        ollama_chat("RÉ", done=False, reason=None),
        ollama_chat("AD", done=False, reason=None),
        ollama_chat("Y", reason="length", eval_count=3),
    ]).encode()
    split = data.index("É".encode()) + 1
    terminal = Reply(blocks=(data[:split], data[split:]))
    early = Reply(blocks=(data,))
    session.sequence = [local(SHOW), terminal, local(SHOW), early]
    events = list(provider.stream(generation()))
    assert terminal.closed and [item.content for item in events[:-1]] == ["RÉ", "AD", "Y"]
    result = events[-1].response
    assert result.content == "RÉADY" and result.status == "incomplete" and result.finish_reason == "length"
    assert result.usage.output_tokens == 3 and result.usage.total_tokens is None
    assert TypeAdapter(StreamEvent).validate_json(events[-1].model_dump_json()) == events[-1]
    with closing(provider.stream(generation())) as events:
        assert next(events).content == "RÉ"
        assert not early.closed
    assert early.closed


@pytest.mark.parametrize(("reply", "code"), [
    (local({"error": SENSITIVE}, status=404), "model_unavailable"),
    (local({"error": SENSITIVE + " does not support tools"}, status=400), "unsupported_capability"),
    (local({"error": SENSITIVE + " context window exceeded"}, status=400), "limit_exceeded"),
    (local({"error": SENSITIVE}, status=429), "rate_limited"),
    (local({"error": SENSITIVE}, status=302), "invalid_configuration"),
    (Reply(blocks=(b"{invalid\n",)), "malformed_response"),
    (Reply(blocks=(json.dumps(ollama_chat("partial", done=False)).encode() + b"\n",)), "interrupted_stream"),
    (Reply(failure=requests.exceptions.ReadTimeout(SENSITIVE)), "read_timeout"),
    (requests.exceptions.ConnectTimeout(SENSITIVE), "connection_timeout"),
])
def test_ollama_stream_failures_close(ollama, reply, code):
    provider, session = ollama
    session.sequence = [local(SHOW), reply]
    problem = assert_error(code, lambda: list(provider.stream(generation())))
    assert problem.retryable == (code in {"rate_limited", "interrupted_stream", "connection_timeout", "read_timeout"})
    if isinstance(reply, Reply):
        assert reply.closed
    assert len(session.calls) == 2


def test_ollama_preflight_embedding_and_refuses_strict_tools(ollama):
    provider, session = ollama
    session.sequence = [local({"capabilities": ["embedding"]}), local(SHOW)]
    assert_error("unsupported_capability", lambda: provider.generate(generation()))
    strict_tool = ToolDefinition(name="lookup", parameters=SCHEMA, strict=True)
    assert_error("unsupported_capability", lambda: provider.generate(generation(tools=(strict_tool,))))
    assert [item[1] for item in session.calls] == ["show", "show"]


class SSE(httpx2.SyncByteStream):
    def __init__(self, events):
        self.events = events
        self.closed = False

    def __iter__(self):
        for index, event in enumerate(self.events):
            if isinstance(event, Exception):
                raise event
            if isinstance(event, bytes):
                yield event
            else:
                payload = {"sequence_number": index, **event}
                yield ("event: " + event["type"] + "\ndata: " + json.dumps(payload) + "\n\n").encode()

    def close(self):
        self.closed = True


class CloudFixture:
    def __init__(self):
        self.queue = []
        self.calls = []
        self.client = None

    def transport(self, **kwargs):
        assert kwargs["trust_env"] is False and kwargs["follow_redirects"] is False
        self.client = httpx2.Client(transport=httpx2.MockTransport(self.send), **kwargs)
        return self.client

    def send(self, request):
        assert request.url.host == "api.openai.com" and request.url.scheme == "https"
        assert request.headers["Authorization"] == "Bearer " + SECRET
        assert "x-ambient" not in request.headers and "openai-project" not in request.headers
        self.calls.append((request.method, request.url.path, json.loads(request.content) if request.content else None))
        assert self.queue, "Unexpected SDK network request"
        status, payload = self.queue.pop(0)
        if isinstance(payload, Exception):
            raise payload
        if isinstance(payload, SSE):
            return httpx2.Response(status, headers={"content-type": "text/event-stream"}, stream=payload)
        if status == 302:
            return httpx2.Response(status, headers={"location": "https://redirect.invalid"})
        return httpx2.Response(status, json=payload)


@pytest.fixture
def cloud(monkeypatch):
    transport = CloudFixture()
    monkeypatch.setattr(openai, "DefaultHttpxClient", transport.transport)
    monkeypatch.setenv("OPENAI_BASE_URL", "https://ambient.invalid/v1")
    monkeypatch.setenv("OPENAI_CUSTOM_HEADERS", "Authorization: Bearer ambient\nX-Ambient: ambient\nOpenAI-Project: ambient")
    with OpenAIProvider(OpenAIConfig(api_key=SECRET)) as provider:
        yield provider, transport
    assert transport.client.is_closed and not transport.queue


REMOTE = {"id": "fixture-model", "object": "model", "owned_by": "provider", "created": 0}


def remote_response(*, status="completed", text="READY", tool=False, refusal=False, counts=None, reason=None):
    if refusal:
        content = {"type": "refusal", "refusal": "Cannot fulfill request."}
    else:
        content = {"type": "output_text", "text": text, "annotations": []}
    items = [{"type": "message", "id": "msg_fixture", "role": "assistant", "status": status, "content": [content]}]
    if tool:
        items.append({"type": "function_call", "id": "fc_fixture", "call_id": "call_fixture",
                      "status": "completed", "name": "lookup", "arguments": '{"answer":"READY"}'})
    return {"id": "resp_fixture", "object": "response", "created_at": 1, "model": "fixture-model", "status": status,
            "output": items, "usage": counts, "incomplete_details": {"reason": reason} if reason else None}


def test_openai_authenticated_discovery_has_no_generation(cloud):
    provider, transport = cloud
    transport.queue = [(200, {"object": "list", "data": [REMOTE]}), (200, {"object": "list", "data": [REMOTE]}), (200, REMOTE)]
    connection = provider.test_connection()
    assert connection.connected and connection.installed_or_accessible_models == 1
    assert connection.model_readiness == "unknown"
    model, = provider.list_models()
    assert model.created_unix == 0 and model.owned_by == "provider"
    assert provider.capabilities(model.id).model_dump() == {
        "text_generation": "unknown", "conversational": "unknown", "streaming": "unknown", "structured_output": "unknown",
        "tool_calling": "unknown", "temperature": "unknown", "context_window": None, "serving_context_window": None,
        "max_output_tokens": None, "reported_features": (),
    }
    assert [call[:2] for call in transport.calls] == [
        ("GET", "/v1/models"), ("GET", "/v1/models"), ("GET", "/v1/models/fixture-model"),
    ]


def test_openai_actual_sdk_payload_and_normalized_output(cloud):
    provider, transport = cloud
    transport.queue = [(200, remote_response(tool=True, counts={"input_tokens": 12, "output_tokens": 0, "total_tokens": 12}))]
    request = generation(model="fixture-model", temperature=0.2, structured_output=StructuredOutput(name="answer", schema=SCHEMA),
                         tools=(ToolDefinition(name="lookup", parameters=SCHEMA, strict=True),))
    result = provider.generate(request)
    assert result.status == "completed" and result.finish_reason == "tool_calls"
    assert result.content == "READY" and result.usage.output_tokens == 0
    assert result.tool_calls[0].id == "call_fixture" and result.tool_calls[0].arguments == '{"answer":"READY"}'
    payload = transport.calls[0][2]
    assert payload["input"] == [message.model_dump() for message in MESSAGES]
    assert payload["store"] is False and payload["stream"] is False and payload["max_output_tokens"] == 32
    assert payload["temperature"] == 0.2
    assert payload["text"]["format"] == {"type": "json_schema", "name": "answer", "schema": SCHEMA, "strict": True}
    assert payload["tools"] == [{"type": "function", "name": "lookup", "description": "", "parameters": SCHEMA, "strict": True}]


def test_openai_streaming_and_refusal_close(cloud):
    provider, transport = cloud
    refused = remote_response(refusal=True)
    stream = SSE([
        {"type": "response.created", "response": {**refused, "status": "in_progress", "output": []}},
        {"type": "response.refusal.delta", "delta": "Cannot fulfill request."},
        {"type": "response.completed", "response": refused},
    ])
    early = SSE([{"type": "response.output_text.delta", "delta": "READY"}])
    transport.queue = [(200, stream), (200, early)]
    events = list(provider.stream(generation(model="fixture-model")))
    assert stream.closed and events[0].type == "refusal_delta"
    assert events[-1].response.finish_reason == "refusal" and events[-1].response.status == "refused"
    assert events[-1].response.usage.input_tokens is None
    assert "temperature" not in transport.calls[0][2]
    with closing(provider.stream(generation(model="fixture-model"))) as events:
        assert next(events).content == "READY"
    assert early.closed


def test_openai_incomplete_stream_terminal_usage(cloud):
    provider, transport = cloud
    terminal = remote_response(status="incomplete", text="RE", reason="max_output_tokens",
                               counts={"input_tokens": 3, "output_tokens": 2, "total_tokens": 5})
    stream = SSE([{"type": "response.output_text.delta", "delta": "RE"},
                  {"type": "response.incomplete", "response": terminal}])
    transport.queue = [(200, stream)]
    events = list(provider.stream(generation()))
    assert [item.type for item in events] == ["text_delta", "finished"]
    assert events[-1].response.finish_reason == "length" and events[-1].response.usage.total_tokens == 5
    assert stream.closed


@pytest.mark.parametrize(("status", "code", "param", "normalized", "retryable"), [
    (401, "invalid_api_key", None, "authentication_failure", False),
    (403, None, None, "permission_denied", False),
    (404, "model_not_found", None, "model_unavailable", False),
    (400, "unsupported_parameter", "temperature", "unsupported_capability", False),
    (400, "context_length_exceeded", None, "limit_exceeded", False),
    (429, "rate_limit_exceeded", None, "rate_limited", True),
    (429, "project_spend_limit_exceeded", None, "quota_restricted", False),
    (500, None, None, "internal_provider_failure", True),
    (302, None, None, "invalid_configuration", False),
])
def test_openai_normalized_http_errors_without_retries(cloud, status, code, param, normalized, retryable):
    provider, transport = cloud
    transport.queue = [(status, {"error": {"message": SECRET + SENSITIVE, "code": code, "param": param}})]
    problem = assert_error(normalized, lambda: provider.generate(generation()))
    assert problem.retryable is retryable and len(transport.calls) == 1


@pytest.mark.parametrize(("error", "normalized"), [
    (httpx2.ConnectError(SENSITIVE), "provider_unavailable"),
    (httpx2.ConnectTimeout(SENSITIVE), "connection_timeout"),
    (httpx2.ReadTimeout(SENSITIVE), "read_timeout"),
])
def test_openai_transport_errors(cloud, error, normalized):
    provider, transport = cloud
    transport.queue = [(200, error)]
    assert_error(normalized, lambda: provider.generate(generation()))


@pytest.mark.parametrize(("events", "code"), [
    ([{"type": "response.output_text.delta", "delta": "partial"}], "interrupted_stream"),
    ([b"event: response.output_text.delta\ndata: {broken\n\n"], "malformed_response"),
    ([{"type": "response.output_text.delta", "delta": "partial"}, httpx2.ReadError(SENSITIVE)], "interrupted_stream"),
    ([{"type": "error", "code": "rate_limit_exceeded", "message": SENSITIVE}], "rate_limited"),
    ([{"type": "response.completed", "response": remote_response(status="incomplete")}], "malformed_response"),
])
def test_openai_failed_streams_are_closed(cloud, events, code):
    provider, transport = cloud
    reply = SSE(events)
    transport.queue = [(200, reply)]
    assert_error(code, lambda: list(provider.stream(generation())))
    assert reply.closed and len(transport.calls) == 1


def test_openai_connection_error_and_minimum_tokens(cloud):
    provider, transport = cloud
    transport.queue = [(401, {"error": {"message": SECRET + SENSITIVE, "code": "invalid_api_key"}})]
    health = provider.test_connection()
    assert not health.connected and health.error.code == "authentication_failure"
    assert SECRET not in health.model_dump_json() and SENSITIVE not in health.model_dump_json()
    assert_error("invalid_request", lambda: provider.generate(generation(max_output_tokens=4)))
    assert [call[:2] for call in transport.calls] == [("GET", "/v1/models")]


def test_ollama_blocks_cloud_backed_models_before_chat(ollama):
    provider, session = ollama
    assert_error("unsupported_capability", lambda: provider.generate(generation(model="fixture:cloud")))
    assert_error("unsupported_capability", lambda: provider.get_model("fixture-cloud:latest"))
    assert not session.calls
    session.sequence = [local({**SHOW, "remote_host": "https://upstream.invalid", "remote_model": "remote"})]
    assert_error("unsupported_capability", lambda: list(provider.stream(generation())))
    assert [call[1] for call in session.calls] == ["show"]


def test_ollama_cloud_only_catalog_is_not_inference_ready(ollama):
    provider, session = ollama
    session.sequence = [local({"models": [{"model": "fixture:cloud", "remote_model": "remote"}]}), local({"version": "1"})]
    health = provider.test_connection()
    assert health.connected and health.status == "no_compatible_models"
    assert [call[1] for call in session.calls] == ["tags", "version"]


def test_ollama_catalogue_enriches_loaded_context_and_chat_metadata_without_generation(ollama):
    provider, session = ollama
    tags = {"models": [{"model": "base:1b"}, {"model": "chat:3b", "digest": "fixture"}]}
    base = {"capabilities": ["completion", "insert"], "template_source": "go_template",
            "template": "{{ .Prompt }}"}
    chat = {**SHOW, "template_source": "go_template", "template": "{{ range .Messages }}{{ .Role }}{{ end }}"}
    session.sequence = [
        local(tags), local({"models": [{"model": "chat:3b", "context_length": 1024}]}),
        local(base), local(chat),
    ]
    base_item, chat_item = provider.catalogue()
    assert base_item.capabilities.text_generation == "supported" and base_item.capabilities.conversational == "unsupported"
    assert chat_item.capabilities.conversational == "supported" and chat_item.digest == "fixture"
    assert chat_item.loaded is True and chat_item.capabilities.serving_context_window == 1024
    assert [call[1] for call in session.calls] == ["tags", "ps", "show", "show"]
