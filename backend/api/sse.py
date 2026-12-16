"""Server event encoding for an already-admitted provider stream."""

import json

from ai.exceptions import ProviderError


_MAX_EVENTS = 2048


def encode_event(event, request_id, provider, model, data):
    payload = {"request_id": request_id, "provider": provider, "model": model, "data": data}
    data_json = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return f"event: {event}\ndata: {data_json}\n\n".encode("utf-8")


def diagnostic_events(request_id, provider, model, source, release):
    def emit(event, data, current_model=model):
        return encode_event(event, request_id, provider, current_model, data)

    try:
        yield emit("accepted", {})
        yield emit("started", {})
        for index, event in enumerate(source, 1):
            if index > _MAX_EVENTS:
                raise ProviderError(provider, "limit_exceeded")
            if event.type == "finished":
                response = event.response
                yield emit("usage", response.usage.model_dump(mode="json"), response.model)
                yield emit("completed", response.model_dump(mode="json", exclude={"tool_calls"}), response.model)
                return
            yield emit("delta", {"kind": event.type, "text": event.content}, event.model)
        raise ProviderError(provider, "interrupted_stream")
    except ProviderError as error:
        yield emit("failed", error.problem.model_dump(mode="json"))
    except Exception:
        yield emit("failed", ProviderError(provider, "internal_provider_failure").problem.model_dump(mode="json"))
    finally:
        release()
