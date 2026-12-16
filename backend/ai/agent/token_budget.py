"""Conservative UTF-8 token estimates and model-specific limits."""

from typing import Annotated
from pydantic import Field

from ai.agent.context import compact
from ai.agent.contracts import AgentContract
from ai.contracts import MAX_OUTPUT_TOKENS, MAX_REQUEST_BYTES


class ContextOverflow(ValueError):
    pass


class TokenPolicy(AgentContract):
    reserved_output: Annotated[int, Field(ge=16, le=MAX_OUTPUT_TOKENS)] = 384
    safety_fraction: Annotated[float, Field(ge=0.05, le=0.5)] = 0.10
    unknown_window: Annotated[int, Field(ge=512, le=4096)] = 2048


class TokenBudget(AgentContract):
    context_window: int
    estimated_capacity: bool
    estimated_input: int
    reserved_output: int
    safety_margin: int
    optional_omitted: int


def estimate(messages, tools=(), structured_output=None):
    payload = {"messages": [message.model_dump(mode="json") for message in messages],
               "tools": [tool.model_dump(mode="json") for tool in tools],
               "format": structured_output.model_dump(mode="json") if structured_output else None}
    return len(compact(payload).encode("utf-8")) + 64


def fit_context(required, optional, tools, structured_output, caps, policy, *, transcript=()):
    known = [value for value in (caps.context_window, caps.serving_context_window) if value is not None]
    window = min(known, default=policy.unknown_window)
    output = min(policy.reserved_output, caps.max_output_tokens or MAX_OUTPUT_TOKENS)
    margin = max(32, int(window * policy.safety_fraction))
    target = min(MAX_REQUEST_BYTES - 1024, window - output - margin)
    messages = list((*required, *transcript))
    position = len(required)
    used = estimate(messages, tools, structured_output)
    if output < 16 or len(messages) > 64 or used > target:
        raise ContextOverflow("Required context cannot fit within the model budget.")
    omitted = 0
    for entry in optional:
        candidate = estimate((*messages[:position], entry, *messages[position:]), tools, structured_output)
        if len(messages) >= 64 or candidate > target:
            omitted += 1
        else:
            messages.insert(position, entry)
            position += 1
            used = candidate
    return tuple(messages), TokenBudget(context_window=window, estimated_capacity=not known,
                                       estimated_input=used, reserved_output=output, safety_margin=margin,
                                       optional_omitted=omitted)
