"""Deterministic compatibility checks and ranking over the selected provider's catalogue."""

import re
from typing import Annotated, Literal

from pydantic import Field

from ai.contracts import Contract, MAX_OUTPUT_TOKENS, ModelCapabilities, ModelId, ModelMetadata, ProviderId


POLICY = "compatible-models-v1"
Capability = Literal["text_generation", "conversational", "streaming", "structured_output", "tool_calling"]
_FEATURES = ("text_generation", "conversational", "streaming", "structured_output", "tool_calling")
_CLOUD_ORDER = ("gpt-5.4-nano", "gpt-5.4-mini")
# Official model cards document these limits and features. Exact aliases only.
_CLOUD_CAPABILITIES = ModelCapabilities(
    text_generation="supported", conversational="supported", streaming="supported", structured_output="supported",
    tool_calling="supported", context_window=400_000, max_output_tokens=128_000,
)


class Requirements(Contract):
    streaming: bool = False
    structured_output: bool = False
    tool_calling: bool = False
    min_context: Annotated[int, Field(gt=0)] | None = None
    min_output: Annotated[int, Field(gt=0, le=MAX_OUTPUT_TOKENS)] | None = None


class Selection(Contract):
    provider: ProviderId
    selected: ModelMetadata | None = None
    status: Literal["selected", "unavailable"]
    policy_revision: str = POLICY
    requirements: Requirements
    required_capabilities: tuple[Capability, ...]
    verified_capabilities: tuple[Capability, ...] = ()
    unknown_capabilities: tuple[Capability, ...] = ()
    capability_source: Literal["provider_metadata", "documented_compatibility"] | None = None
    rationale: str
    resources: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    alternatives: tuple[ModelId, ...] = ()


def capabilities_for(model):
    if model.provider == "openai" and model.id in _CLOUD_ORDER:
        data = model.capabilities.model_dump()
        defaults = _CLOUD_CAPABILITIES.model_dump()
        return ModelCapabilities(**{
            key: defaults[key] if value is None or value == "unknown" else value
            for key, value in data.items()
        })
    return model.capabilities


def _compatible(caps, required, requirements):
    known_context = [value for value in (caps.context_window, caps.serving_context_window) if value is not None]
    return (
        all(getattr(caps, feature) == "supported" for feature in required)
        and (requirements.min_context is None or min(known_context, default=0) >= requirements.min_context)
        and (requirements.min_output is None or (caps.max_output_tokens or 0) >= requirements.min_output)
    )


def _parameter_billions(size):
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([MBT])", size or "", re.I)
    if not match:
        return None
    value, scale = match.groups()
    return float(value) * {"m": 0.001, "b": 1, "t": 1000}[scale.lower()]


def _local_rank(model, caps):
    size = _parameter_billions(model.parameter_size)
    band = 0 if size is not None and size <= 8 else 1 if size is None else 2
    quantized = bool(re.fullmatch(r"Q[2-8](?:_[A-Z0-9]+)*", model.quantization or "", re.I))
    return band, model.loaded is not True, size if size is not None else 0, not quantized, -(caps.context_window or 0)


def select_model(provider, catalogue, requirements=Requirements(), *, preferences=(), override=None):
    required = (*_FEATURES[:2], *(name for name in _FEATURES[2:] if getattr(requirements, name)))
    candidates = []
    for model in catalogue:
        if model.provider != provider or (provider == "ollama" and model.deployment == "remote"):
            continue
        caps = capabilities_for(model)
        if _compatible(caps, required, requirements):
            rank = _local_rank(model, caps) if provider == "ollama" else (
                _CLOUD_ORDER.index(model.id) if model.id in _CLOUD_ORDER else len(_CLOUD_ORDER),
            )
            preference = preferences.index(model.id) if model.id in preferences else len(preferences)
            candidates.append(((preference, *rank, model.id), model, caps))
    candidates.sort(key=lambda item: item[0])
    qualified = [item for item in candidates if override is None or item[1].id == override]
    if not qualified:
        reason = ("The requested model is missing or its compatibility is unverified." if override else
                  "The provider returned an empty catalogue." if not catalogue else
                  "No available model has verified support for all required capabilities and limits.")
        return Selection(provider=provider, status="unavailable", requirements=requirements,
                         required_capabilities=required, rationale=reason,
                         alternatives=tuple(item[1].id for item in candidates[:5]))
    _, model, caps = qualified[0]
    if override:
        rationale = "The explicit model override meets the operation requirements."
    elif model.id in preferences:
        rationale = "The highest configured compatible preference was available."
    elif provider == "ollama":
        rationale = "Compatible local catalogue ranked by size band, loaded status, parameter size, quantization, context, then model ID."
    else:
        rationale = "The highest-ranked accessible model in the documented compatibility policy met the requirements."
    size = model.parameter_size or "unknown"
    resources = (
        f"Reported parameters: {size}.",
        f"Reported quantization: {model.quantization or 'unknown'}.",
        f"Loaded status: {model.loaded if model.loaded is not None else 'unknown'}.",
        "GPU and RAM fit were not measured.",
    ) if provider == "ollama" else ("Cost preference applies only to documented catalogue entries.",)
    unknown = tuple(feature for feature in _FEATURES if getattr(caps, feature) == "unknown")
    return Selection(
        provider=provider, status="selected", selected=model.model_copy(update={"capabilities": caps}),
        requirements=requirements, required_capabilities=required,
        verified_capabilities=tuple(feature for feature in _FEATURES if getattr(caps, feature) == "supported"),
        unknown_capabilities=unknown,
        capability_source="documented_compatibility" if provider == "openai" and model.id in _CLOUD_ORDER else "provider_metadata",
        rationale=rationale, resources=resources,
        warnings=("Compatibility metadata does not establish successful inference.",),
        alternatives=tuple(item[1].id for item in candidates if item[1].id != model.id)[:5],
    )
