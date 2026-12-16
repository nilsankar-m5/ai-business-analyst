"""Native Ollama transport restricted to a numeric loopback destination."""

from contextlib import contextmanager
from dataclasses import dataclass
import json
import re
from time import monotonic

import requests
from pydantic import TypeAdapter, ValidationError

from ai.contracts import (MAX_RESPONSE_BYTES, AssistantToolTurn, ToolObservation, ConnectionResult, GenerationResponse, ModelCapabilities, ModelId,
                          ModelMetadata, OllamaConfig, StreamEnd, TextDelta, ToolCall)
from ai.exceptions import ProviderError, status_error
from ai.providers.base import Provider, usage


MODEL_ID = TypeAdapter(ModelId)
MAX_HEALTH_PROBES = 8
CLOUD_MODEL = re.compile(r"(?::cloud|-cloud(?::[^/]+)?)$", re.I)


@dataclass
class ChatChunk:
    model: str | None
    content: str
    done: bool
    reason: str | None
    calls: tuple[ToolCall, ...]
    input_tokens: int | None
    output_tokens: int | None


def _string(value):
    return value if isinstance(value, str) and 0 < len(value) <= 256 else None


class OllamaProvider(Provider):
    id = "ollama"

    def __init__(self, config: OllamaConfig | None = None):
        try:
            self._config = OllamaConfig.model_validate(config.model_dump() if config is not None else {})
        except (AttributeError, ValidationError):
            raise ProviderError(self.id, "invalid_configuration") from None
        self._session = requests.Session()
        self._session.trust_env = False
        self._closed = False

    def close(self):
        if not self._closed:
            self._closed = True
            self._session.close()

    @contextmanager
    def _response(self, method, path, *, payload=None, timeout=None):
        if self._closed:
            raise ProviderError(self.id, "invalid_configuration")
        budget = self._config.read_timeout if timeout is None else timeout
        try:
            with self._session.request(
                method, self._config.endpoint + path, json=payload, stream=True, allow_redirects=False,
                timeout=(min(self._config.connect_timeout, budget), min(self._config.read_timeout, budget)),
            ) as response:
                if response.status_code != 200:
                    if response.status_code in {400, 422, 500}:
                        problem = self._http_problem(response)
                        if problem is not None:
                            raise problem
                    raise status_error(self.id, response.status_code, missing_model=path in {"/api/show", "/api/chat"})
                yield response
        except requests.exceptions.ConnectTimeout:
            raise ProviderError(self.id, "connection_timeout") from None
        except requests.exceptions.ReadTimeout:
            raise ProviderError(self.id, "read_timeout") from None
        except requests.exceptions.Timeout:
            raise ProviderError(self.id, "read_timeout") from None
        except requests.exceptions.ConnectionError as error:
            # Requests wraps some read timeouts raised by iter_content as ConnectionError.
            wrapped = getattr(error, "args", ())
            read_timeout = bool(wrapped and type(wrapped[0]).__name__ == "ReadTimeoutError")
            raise ProviderError(self.id, "read_timeout" if read_timeout else "provider_unavailable") from None
        except requests.exceptions.RequestException:
            raise ProviderError(self.id, "interrupted_stream") from None

    def _http_problem(self, response):
        try:
            body = self._decode(self._bytes(response, monotonic(), self._config.read_timeout))
        except ProviderError:
            return None
        return self._error_payload(body, response.status_code)

    def _error_payload(self, body, status=None):
        if "error" not in body:
            return None
        raw = body["error"]
        if not isinstance(raw, str) or not raw:
            return ProviderError(self.id, "malformed_response", status)
        message = raw.lower()
        if "does not support" in message or "not supported" in message:
            code = "unsupported_capability"
        elif any(phrase in message for phrase in ("context length", "context window", "too many tokens")):
            code = "limit_exceeded"
        elif "model" in message and "not found" in message:
            code = "model_unavailable"
        elif "invalid" in message or status in {400, 422}:
            code = "invalid_request"
        else:
            code = "internal_provider_failure"
        return ProviderError(self.id, code, status)

    def _blocks(self, response, start, timeout):
        amount = 0
        for chunk in response.iter_content(chunk_size=1024):
            self._remaining(start, timeout)
            amount += len(chunk)
            if amount > MAX_RESPONSE_BYTES:
                raise ProviderError(self.id, "limit_exceeded")
            if chunk:
                yield chunk

    def _bytes(self, response, start, timeout):
        return b"".join(self._blocks(response, start, timeout))

    def _decode(self, payload):
        try:
            data = json.loads(payload)
        except (ValueError, RecursionError):
            raise ProviderError(self.id, "malformed_response") from None
        if not isinstance(data, dict):
            raise ProviderError(self.id, "malformed_response")
        return data

    def _json(self, method, path, *, payload=None, timeout=None):
        start = monotonic()
        budget = self._config.read_timeout if timeout is None else timeout
        with self._response(method, path, payload=payload, timeout=budget) as response:
            data = self._decode(self._bytes(response, start, budget))
        if problem := self._error_payload(data):
            raise problem
        return data

    def list_models(self):
        rows = self._json("GET", "/api/tags").get("models")
        if not isinstance(rows, list):
            raise ProviderError(self.id, "malformed_response")
        return tuple(self._metadata(row) for row in rows)

    def catalogue(self):
        entries = sorted(self.list_models(), key=lambda model: model.id)
        loaded = None
        try:
            rows = self._json("GET", "/api/ps", timeout=min(2, self._config.read_timeout)).get("models")
            if isinstance(rows, list) and all(isinstance(row, dict) and isinstance(
                row.get("model") or row.get("name"), str
            ) for row in rows):
                loaded = {row.get("model") or row["name"]: row.get("context_length") for row in rows}
        except ProviderError:
            pass
        started = monotonic()
        budget = min(self._config.read_timeout, 12.0)
        remaining_probes = 24
        enriched = []
        for model in entries:
            if model.deployment != "remote" and remaining_probes and monotonic() - started < budget:
                remaining_probes -= 1
                try:
                    details = self._show(model.id, self._remaining(started, budget))
                except ProviderError:
                    pass
                else:
                    model = details.model_copy(update={"digest": model.digest})
            if loaded is not None:
                context = loaded.get(model.id)
                caps = model.capabilities
                if type(context) is int and context > 0 and caps.serving_context_window is None:
                    caps = caps.model_copy(update={"serving_context_window": context})
                model = model.model_copy(update={"loaded": model.id in loaded, "capabilities": caps})
            enriched.append(model)
        return tuple(enriched)

    def _metadata(self, row, model=None):
        if not isinstance(row, dict):
            raise ProviderError(self.id, "malformed_response")
        details = row.get("details", {})
        features = row.get("capabilities")
        if not isinstance(details, dict) or (
            features is not None and (not isinstance(features, list) or not all(isinstance(item, str) for item in features))
        ):
            raise ProviderError(self.id, "malformed_response")
        model_info = row.get("model_info", {})
        if not isinstance(model_info, dict):
            raise ProviderError(self.id, "malformed_response")
        architecture = model_info.get("general.architecture")
        context = model_info.get(f"{architecture}.context_length") if isinstance(architecture, str) else None
        if features is None:
            text = tools = "unknown"
        else:
            text = "supported" if "completion" in features else (
                "unsupported" if "embedding" in features else "unknown"
            )
            tools = "supported" if "tools" in features else ("unsupported" if features else "unknown")
        template = row.get("template")
        source = row.get("template_source")
        conversational = "unknown"
        if text == "unsupported":
            conversational = "unsupported"
        elif text == "supported":
            if source in ("renderer_parser", "gguf_chat_template") or isinstance(template, str) and (
                (".Messages" in template and ".Role" in template) or (".System" in template and ".Prompt" in template)
            ):
                conversational = "supported"
            elif features and "insert" in features:
                conversational = "unsupported"
        serving_context = row.get("serving_context_length")
        identifier = model if model is not None else row.get("model") or row.get("name")
        if not isinstance(identifier, str):
            raise ProviderError(self.id, "malformed_response")
        remote = bool(CLOUD_MODEL.search(identifier) or row.get("remote_host") or row.get("remote_model"))
        try:
            return ModelMetadata(
                provider=self.id, id=identifier, deployment="remote" if remote else "local",
                digest=_string(row.get("digest")), family=_string(details.get("family")),
                parameter_size=_string(details.get("parameter_size")),
                quantization=_string(details.get("quantization_level")),
                capabilities=ModelCapabilities(text_generation=text, conversational=conversational, streaming=text, tool_calling=tools,
                    context_window=context if type(context) is int and context > 0 else None,
                    serving_context_window=serving_context if type(serving_context) is int and serving_context > 0 else None,
                    reported_features=tuple(features or ())),
            )
        except ValidationError:
            raise ProviderError(self.id, "malformed_response") from None

    def _show(self, model, timeout=None):
        try:
            model = MODEL_ID.validate_python(model)
        except ValidationError:
            raise ProviderError(self.id, "invalid_request") from None
        if CLOUD_MODEL.search(model):
            raise ProviderError(self.id, "unsupported_capability")
        return self._metadata(self._json("POST", "/api/show", payload={"model": model}, timeout=timeout), model)

    def get_model(self, model: ModelId):
        return self._show(model)

    def test_connection(self):
        try:
            rows = self.list_models()
        except ProviderError as error:
            return ConnectionResult(provider=self.id, connected=False, status="failed", error=error.problem)
        warnings = []
        try:
            version = self._json("GET", "/api/version").get("version")
            if _string(version) is None:
                raise ProviderError(self.id, "malformed_response")
        except ProviderError:
            version = None
            warnings.append("The server version could not be verified.")
        if not rows:
            return ConnectionResult(provider=self.id, connected=True, status="no_models", service_version=version,
                                    installed_or_accessible_models=0, model_readiness="none", warnings=tuple(warnings))
        metadata = []
        # Bound readiness probes independently of catalog size. A metadata failure leaves readiness unknown.
        probe_started = monotonic()
        probe_budget = min(self._config.read_timeout, 10.0)
        for model in rows[:MAX_HEALTH_PROBES]:
            try:
                if model.deployment == "remote":
                    capability = "unsupported"
                else:
                    shown = self._show(model.id, self._remaining(probe_started, probe_budget))
                    capability = "unsupported" if shown.deployment == "remote" else shown.capabilities.text_generation
            except ProviderError:
                capability = "unknown"
            metadata.append(capability)
            if capability == "supported" or monotonic() - probe_started >= probe_budget:
                break
        if "supported" in metadata:
            status, readiness = "models_available", "metadata_only"
            warnings.append("At least one installed model reports text completion. Inference was not tested.")
        elif len(metadata) == len(rows) and all(item == "unsupported" for item in metadata):
            status, readiness = "no_compatible_models", "none"
        else:
            status, readiness = "reachable", "unknown"
            warnings.append("The installed catalog did not establish text generation readiness.")
        return ConnectionResult(provider=self.id, connected=True, status=status, service_version=version,
                                installed_or_accessible_models=len(rows), model_readiness=readiness, warnings=tuple(warnings))

    @staticmethod
    def _messages(messages):
        items = []
        for message in messages:
            if isinstance(message, AssistantToolTurn):
                calls = []
                for call in message.calls:
                    try:
                        arguments = json.loads(call.arguments)
                    except ValueError:
                        arguments = {}
                    function = {"name": call.name, "arguments": arguments if isinstance(arguments, dict) else {}}
                    calls.append({"function": function, **({"id": call.id} if call.id else {})})
                items.append({"role": "assistant", "content": message.content, "tool_calls": calls})
            elif isinstance(message, ToolObservation):
                items.append({"role": "tool", "tool_name": message.name, "content": message.content,
                              **({"tool_call_id": message.call_id} if message.call_id else {})})
            else:
                items.append(message.model_dump())
        return items

    def _chat_payload(self, request, start, *, stream):
        model = self._show(request.model, self._remaining(start, request.timeout))
        capabilities = model.capabilities
        if model.deployment == "remote" or capabilities.text_generation == "unsupported" or (
            request.tools and capabilities.tool_calling == "unsupported"
        ):
            raise ProviderError(self.id, "unsupported_capability")
        # Ollama accepts a schema but does not expose a per-request strictness switch.
        if (request.structured_output is not None and not request.structured_output.strict) or any(
            tool.strict for tool in request.tools
        ):
            raise ProviderError(self.id, "unsupported_capability")
        options = {"num_predict": request.max_output_tokens}
        if request.temperature is not None:
            options["temperature"] = request.temperature
        payload = {"model": request.model, "messages": self._messages(request.messages),
                   "options": options, "stream": stream}
        if request.concise and "thinking" in capabilities.reported_features:
            payload["think"] = False
        if request.structured_output is not None:
            payload["format"] = request.structured_output.schema_definition
        if request.tools:
            payload["tools"] = [{"type": "function", "function": tool.model_dump(exclude={"strict"})} for tool in request.tools]
        return payload

    def _chunk(self, data):
        if problem := self._error_payload(data):
            raise problem
        done = data.get("done")
        message = data.get("message")
        model, reason = data.get("model"), data.get("done_reason")
        if type(done) is not bool or (model is not None and not isinstance(model, str)) or (
            reason is not None and not isinstance(reason, str)
        ) or (message is not None and not isinstance(message, dict)) or (message is None and not done):
            raise ProviderError(self.id, "malformed_response")
        if message is None:
            message = {}
        content, raw_calls = message.get("content", ""), message.get("tool_calls", [])
        if not isinstance(content, str) or not isinstance(raw_calls, list):
            raise ProviderError(self.id, "malformed_response")
        calls = []
        for call in raw_calls:
            if not isinstance(call, dict) or not isinstance(call.get("function"), dict):
                raise ProviderError(self.id, "malformed_response")
            function = call["function"]
            arguments = function.get("arguments")
            if not isinstance(arguments, (str, dict)):
                raise ProviderError(self.id, "malformed_response")
            try:
                raw = arguments if isinstance(arguments, str) else json.dumps(arguments, allow_nan=False)
                calls.append(ToolCall(id=call.get("id"), name=function.get("name"), arguments=raw))
            except (ValueError, RecursionError):
                raise ProviderError(self.id, "malformed_response") from None
        return ChatChunk(model, content, done, reason, tuple(calls), data.get("prompt_eval_count"), data.get("eval_count"))

    def _final(self, request, chunk, start, content, calls, model=None):
        reason = {"stop": "tool_calls" if calls else "stop", "length": "length"}.get(chunk.reason, "unknown")
        try:
            return GenerationResponse(
                provider=self.id, model=chunk.model or model or request.model, content=content,
                status="incomplete" if reason == "length" else "completed", finish_reason=reason,
                usage=usage(self.id, chunk.input_tokens, chunk.output_tokens),
                duration_seconds=monotonic() - start, tool_calls=tuple(calls),
                warnings=("Ollama did not report a recognized finish reason.",) if reason == "unknown" else (),
            )
        except ValidationError:
            raise ProviderError(self.id, "malformed_response") from None

    def generate(self, request):
        request = self._request(request)
        start = monotonic()
        payload = self._chat_payload(request, start, stream=False)
        data = self._json("POST", "/api/chat", payload=payload, timeout=self._remaining(start, request.timeout))
        chunk = self._chunk(data)
        if not chunk.done or data.get("message") is None:
            raise ProviderError(self.id, "malformed_response")
        return self._final(request, chunk, start, chunk.content, chunk.calls)

    def _lines(self, response, start, timeout):
        pending = bytearray()
        for block in self._blocks(response, start, timeout):
            *lines, tail = block.split(b"\n")
            if not lines:
                pending.extend(tail)
                continue
            pending.extend(lines[0])
            if pending.strip():
                yield self._decode(pending)
            for line in lines[1:]:
                if line.strip():
                    yield self._decode(line)
            pending = bytearray(tail)
        if pending.strip():
            yield self._decode(pending)

    def stream(self, request):
        request = self._request(request)
        start = monotonic()
        payload = self._chat_payload(request, start, stream=True)
        pieces, calls = [], []
        model = request.model
        final = None
        try:
            with self._response("POST", "/api/chat", payload=payload, timeout=self._remaining(start, request.timeout)) as response:
                for data in self._lines(response, start, request.timeout):
                    chunk = self._chunk(data)
                    if chunk.model:
                        try:
                            model = MODEL_ID.validate_python(chunk.model)
                        except ValidationError:
                            raise ProviderError(self.id, "malformed_response") from None
                    if chunk.content:
                        pieces.append(chunk.content)
                    calls.extend(chunk.calls)
                    if chunk.content:
                        yield TextDelta(type="text_delta", provider=self.id, model=model, content=chunk.content)
                    if chunk.done:
                        final = self._final(request, chunk, start, "".join(pieces), calls, model)
                        break
        except ProviderError as error:
            if (pieces or calls) and error.problem.code == "provider_unavailable" and error.problem.status_code is None:
                raise ProviderError(self.id, "interrupted_stream") from None
            raise
        if final is None:
            raise ProviderError(self.id, "interrupted_stream")
        yield StreamEnd(response=final)
