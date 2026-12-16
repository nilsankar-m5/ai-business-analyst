"""OpenAI Responses API adapter using the installed Python SDK."""

from collections.abc import Mapping
from contextlib import contextmanager
from time import monotonic

import openai
from pydantic import TypeAdapter, ValidationError

from ai.contracts import (MAX_RESPONSE_BYTES, AssistantToolTurn, ToolObservation, ConnectionResult, GenerationResponse, ModelId, ModelMetadata,
                          OpenAIConfig, StreamEnd, TextDelta, ToolCall)
from ai.exceptions import ProviderError, status_error
from ai.providers.base import Provider, usage


_BASE = "https://api.openai.com/v1"
_MODEL_ID = TypeAdapter(ModelId)
_TERMINAL_EVENTS = {
    "response.completed": "completed", "response.incomplete": "incomplete",
    "response.failed": "failed", "response.cancelled": "cancelled",
}
_QUOTA_CODES = {
    "insufficient_quota", "billing_hard_limit_reached", "credit_balance_exhausted", "billing_not_active",
    "organization_spend_limit_exceeded", "project_spend_limit_exceeded", "api_key_spend_limit_exceeded",
    "organization_usage_limit_exceeded",
}
_CONTEXT_CODES = {"context_length_exceeded", "max_output_tokens_exceeded", "string_above_max_length"}
_CAPABILITY_FIELDS = {"temperature", "text", "text.format", "tools", "stream", "max_output_tokens"}
_TRANSPORT_HEADERS = {"accept-encoding", "connection", "user-agent"}


class OpenAIProvider(Provider):
    id = "openai"

    def __init__(self, config: OpenAIConfig):
        try:
            self._config = OpenAIConfig(
                api_key=config.api_key, connect_timeout=config.connect_timeout, read_timeout=config.read_timeout,
            )
        except (AttributeError, ValidationError):
            raise ProviderError(self.id, "invalid_configuration") from None
        secret = self._config.api_key.get_secret_value()

        def enforce_transport(request):
            url = request.url
            if (url.scheme, url.host, url.port) not in {
                ("https", "api.openai.com", None), ("https", "api.openai.com", 443)
            } or not url.path.startswith("/v1/"):
                raise ProviderError(self.id, "invalid_configuration")
            # The SDK can inherit custom headers from the environment. Keep only the transport headers we own.
            for name in tuple(request.headers.keys()):
                if name.lower() not in _TRANSPORT_HEADERS:
                    del request.headers[name]
            request.headers["Host"] = "api.openai.com"
            request.headers["Authorization"] = f"Bearer {secret}"
            request.headers["Accept"] = "text/event-stream, application/json"
            if request.method == "POST":
                request.headers["Content-Type"] = "application/json"
                request.headers["Content-Length"] = str(len(request.content))

        transport = openai.DefaultHttpxClient(
            trust_env=False, follow_redirects=False, event_hooks={"request": [enforce_transport]},
        )
        try:
            self._client = openai.OpenAI(
                api_key=secret, base_url=_BASE, max_retries=0, timeout=self._timeout(self._config.read_timeout),
                http_client=transport, organization="", project="", admin_api_key="", webhook_secret="",
            )
        except (openai.OpenAIError, ValueError):
            transport.close()
            raise ProviderError(self.id, "invalid_configuration") from None
        self._closed = False

    def _timeout(self, budget):
        read = min(budget, self._config.read_timeout)
        return openai.Timeout(read, connect=min(budget, self._config.connect_timeout))

    def close(self):
        if not self._closed:
            self._closed = True
            self._client.close()

    def _problem(self, *, code=None, kind=None, parameter=None, status=None, missing_model=False):
        code = code if isinstance(code, str) else None
        parameter = parameter if isinstance(parameter, str) else None
        if code in _QUOTA_CODES or kind == "insufficient_quota":
            error = "quota_restricted"
        elif code in _CONTEXT_CODES:
            error = "limit_exceeded"
        elif code in {"model_not_found", "model_unavailable"}:
            error = "model_unavailable"
        elif code in {"unsupported_parameter", "unsupported_value", "unsupported_model"} and (
            parameter in _CAPABILITY_FIELDS or (parameter is not None and parameter.startswith(("text.format.", "tools[")))
            or code == "unsupported_model"
        ):
            error = "unsupported_capability"
        elif code in {"rate_limit_exceeded", "slow_down"} or kind == "rate_limit_error":
            error = "rate_limited"
        elif code in {"invalid_api_key", "invalid_authentication"}:
            error = "authentication_failure"
        elif code == "server_is_overloaded":
            error = "provider_unavailable"
        elif status is not None:
            return status_error(self.id, status, missing_model=missing_model)
        else:
            error = "internal_provider_failure"
        return ProviderError(self.id, error, status)

    @contextmanager
    def _errors(self, *, missing_model=False, stream=False):
        if self._closed:
            raise ProviderError(self.id, "invalid_configuration")
        try:
            yield
        except ProviderError:
            raise
        except openai.APITimeoutError as error:
            cause = type(error.__cause__).__name__
            raise ProviderError(self.id, "connection_timeout" if cause == "ConnectTimeout" else "read_timeout") from None
        except openai.APIStatusError as error:
            raise self._problem(code=error.code, kind=error.type, parameter=error.param,
                                status=error.status_code, missing_model=missing_model) from None
        except openai.APIConnectionError as error:
            cause = error.__cause__
            if isinstance(cause, ProviderError):
                raise cause from None
            interrupted = stream and type(cause).__name__ in {"ReadError", "RemoteProtocolError", "StreamClosed"}
            raise ProviderError(self.id, "interrupted_stream" if interrupted else "provider_unavailable") from None
        except (openai.APIResponseValidationError, ValidationError, ValueError, TypeError, AttributeError, RecursionError):
            raise ProviderError(self.id, "malformed_response") from None
        except openai.APIError as error:
            # The SDK can raise an APIError for an SSE error instead of yielding an event.
            body = error.body if isinstance(error.body, Mapping) else {}
            raise self._problem(code=body.get("code"), kind=body.get("type"), parameter=body.get("param")) from None
        except Exception as error:
            # Some SDK streaming transport errors are underlying HTTP exceptions.
            cause = type(error).__name__
            if cause in {"ReadTimeout", "ConnectTimeout"}:
                code = "read_timeout" if cause == "ReadTimeout" else "connection_timeout"
            elif stream and cause in {"ReadError", "RemoteProtocolError", "StreamClosed", "NetworkError"}:
                code = "interrupted_stream"
            else:
                code = "internal_provider_failure"
            raise ProviderError(self.id, code) from None

    def _metadata(self, model):
        return ModelMetadata(provider=self.id, id=model.id, deployment="remote", owned_by=getattr(model, "owned_by", None),
                             created_unix=getattr(model, "created", None))

    def list_models(self):
        with self._errors():
            snapshot = self._client.models.list(timeout=self._timeout(self._config.read_timeout))
            if not isinstance(snapshot.data, list):
                raise ProviderError(self.id, "malformed_response")
            return tuple(self._metadata(model) for model in snapshot.data)

    def get_model(self, model: ModelId):
        try:
            model = _MODEL_ID.validate_python(model)
        except ValidationError:
            raise ProviderError(self.id, "invalid_request") from None
        with self._errors(missing_model=True):
            return self._metadata(self._client.models.retrieve(model, timeout=self._timeout(self._config.read_timeout)))

    def test_connection(self):
        try:
            models = self.list_models()
        except ProviderError as error:
            return ConnectionResult(provider=self.id, connected=False, status="failed", error=error.problem)
        return ConnectionResult(
            provider=self.id, connected=True, status="reachable" if models else "no_models",
            installed_or_accessible_models=len(models), model_readiness="unknown" if models else "none",
            warnings=("Model listing verifies account access. Inference capabilities remain unverified.",),
        )

    def _input(self, messages):
        items = []
        for message in messages:
            if isinstance(message, AssistantToolTurn):
                if message.content:
                    items.append({"role": "assistant", "content": message.content})
                for call in message.calls:
                    if not call.id:
                        raise ProviderError(self.id, "invalid_request")
                    items.append({"type": "function_call", "call_id": call.id,
                                  "name": call.name, "arguments": call.arguments})
            elif isinstance(message, ToolObservation):
                items.append({"type": "function_call_output", "call_id": message.call_id, "output": message.content})
            else:
                items.append(message.model_dump())
        return items

    def _payload(self, request, start, stream):
        payload = {
            "model": request.model, "input": self._input(request.messages),
            "max_output_tokens": request.max_output_tokens, "store": False,
            "stream": stream, "timeout": self._timeout(self._remaining(start, request.timeout)),
        }
        if request.max_output_tokens < 16:
            # The Responses API has a documented minimum independent of the selected model.
            raise ProviderError(self.id, "invalid_request")
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.structured_output is not None:
            format_ = request.structured_output.model_dump(by_alias=True)
            payload["text"] = {"format": {"type": "json_schema", **format_}}
        if request.tools:
            payload["tools"] = [{"type": "function", **tool.model_dump()} for tool in request.tools]
        return payload

    def _final(self, response, start):
        status = response.status
        if status == "failed":
            error = getattr(response, "error", None)
            raise self._problem(code=getattr(error, "code", None))
        if status not in {"completed", "incomplete", "cancelled"} or not isinstance(response.output, list):
            raise ProviderError(self.id, "malformed_response")
        text, refusals, calls, warnings = [], [], [], []
        for item in response.output:
            if item.type == "function_call":
                calls.append(ToolCall(id=item.call_id, name=item.name, arguments=item.arguments))
            elif item.type == "message":
                if not isinstance(item.content, list):
                    raise ProviderError(self.id, "malformed_response")
                for part in item.content:
                    if part.type == "output_text":
                        text.append(part.text)
                    elif part.type == "refusal":
                        refusals.append(part.refusal)
                    else:
                        warnings.append("Unrecognized response content was omitted.")
            elif item.type != "reasoning":
                warnings.append("An unrecognized response item was omitted.")
        content = "".join(text)
        refusal = "".join(refusals) or None
        if len(content.encode("utf-8")) + len((refusal or "").encode("utf-8")) + sum(
            len(call.arguments.encode("utf-8")) for call in calls
        ) > MAX_RESPONSE_BYTES:
            raise ProviderError(self.id, "limit_exceeded")
        if status == "cancelled":
            reason = "cancelled"
        elif status == "incomplete":
            details = getattr(response, "incomplete_details", None)
            reason = {"max_output_tokens": "length", "content_filter": "content_filter"}.get(
                getattr(details, "reason", None), "unknown",
            )
            if reason == "unknown":
                warnings.append("OpenAI did not report a recognized reason for the incomplete response.")
        elif refusal:
            status, reason = "refused", "refusal"
        else:
            reason = "tool_calls" if calls else "stop"
        reported_usage = getattr(response, "usage", None)
        return GenerationResponse(
            provider=self.id, model=response.model, content=content, status=status, finish_reason=reason,
            usage=usage(self.id, getattr(reported_usage, "input_tokens", None),
                        getattr(reported_usage, "output_tokens", None), getattr(reported_usage, "total_tokens", None)),
            duration_seconds=monotonic() - start, tool_calls=tuple(calls), refusal=refusal,
            warnings=tuple(dict.fromkeys(warnings)),
        )

    def generate(self, request):
        request = self._request(request)
        start = monotonic()
        with self._errors(missing_model=True):
            response = self._client.responses.create(**self._payload(request, start, False))
            self._remaining(start, request.timeout)
            return self._final(response, start)

    def stream(self, request):
        request = self._request(request)
        start = monotonic()
        final = None
        model = request.model
        amount = 0
        with self._errors(missing_model=True, stream=True):
            with self._client.responses.create(**self._payload(request, start, True)) as events:
                for event in events:
                    self._remaining(start, request.timeout)
                    kind = event.type
                    if kind in _TERMINAL_EVENTS:
                        if event.response.status != _TERMINAL_EVENTS[kind]:
                            raise ProviderError(self.id, "malformed_response")
                        final = self._final(event.response, start)
                        break
                    if kind == "error":
                        raise self._problem(code=getattr(event, "code", None), parameter=getattr(event, "param", None))
                    if kind == "response.created":
                        model = _MODEL_ID.validate_python(event.response.model)
                    if kind in {"response.output_text.delta", "response.refusal.delta"}:
                        if not isinstance(event.delta, str):
                            raise ProviderError(self.id, "malformed_response")
                        amount += len(event.delta.encode("utf-8"))
                        if amount > MAX_RESPONSE_BYTES:
                            raise ProviderError(self.id, "limit_exceeded")
                        yield TextDelta(type="text_delta" if kind == "response.output_text.delta" else "refusal_delta",
                                        provider=self.id, model=model, content=event.delta)
        if final is None:
            raise ProviderError(self.id, "interrupted_stream")
        yield StreamEnd(response=final)
