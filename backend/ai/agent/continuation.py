"""Bounded candidate assembly and the persisted PTO contract."""

from typing import Annotated, Literal

from uuid import UUID

from pydantic import Field, StringConstraints, model_validator

from ai.agent.contracts import AgentContract, EvidenceReference
from ai.agent.state import ExecutionCounters, RemainingBudget
from ai.agent.token_budget import TokenBudget
from ai.contracts import ModelId, ProviderId, TokenUsage
from analytics.contracts import Id

Termination = Literal["length", "incomplete", "interrupted", "context_limit", "unknown"]
Segment = Annotated[str, StringConstraints(min_length=1, max_length=16_000)]


class ContinuationPolicy(AgentContract):
    max_requests: Annotated[int, Field(ge=0, le=2)] = 2


class CheckpointScope(AgentContract):
    request_id: UUID
    conversation_id: UUID
    project_id: Id
    dataset_id: Id
    version_id: Id
    provider: ProviderId
    model: ModelId


class Checkpoint(AgentContract):
    context: CheckpointScope
    version_sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    objective: Annotated[str, StringConstraints(min_length=1, max_length=16_000)]
    remaining_objective: str = "Complete the original response without repeating completed sections."
    segments: tuple[Segment, ...] = Field(max_length=16)
    evidence: tuple[EvidenceReference, ...] = Field(max_length=100)
    counters: ExecutionCounters
    remaining: RemainingBudget
    budgets: tuple[TokenBudget, ...]
    reports: tuple[TokenUsage, ...]
    reason: Termination
    finish_reason: str | None = None
    continuations: Annotated[int, Field(ge=0, le=2)]
    tool_fingerprints: tuple[str, ...] = ()

    @model_validator(mode="after")
    def evidence_scope(self):
        ctx = self.context
        if any((ref.project_id, ref.dataset_id, ref.version_id, ref.version_sha256) !=
               (ctx.project_id, ctx.dataset_id, ctx.version_id, self.version_sha256) for ref in self.evidence):
            raise ValueError("Checkpoint evidence must match its immutable scope.")
        return self


def new_segment(segments, text):
    """Remove exact repeats and an exact suffix-prefix overlap at a word boundary."""
    text = text.strip()
    if not text or any(text in section for section in segments):
        return ""
    prior = "\n\n".join(segments)
    for size in range(min(len(prior), len(text), 512), 11, -1):
        if prior.endswith(text[:size]) and (size == len(text) or not text[size].isalnum()):
            return text[size:].strip()
    return text


def complete_paragraphs(text):
    """The final fragment of a clipped native reply may end inside a sentence."""
    return tuple(part.strip() for part in text.split("\n\n")[:-1] if part.strip())
