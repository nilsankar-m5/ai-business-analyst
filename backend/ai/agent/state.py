"""Immutable lifecycle snapshots and budget representation without scheduling or enforcement."""

from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from ai.agent.contracts import AgentContract, AgentError, ExecutionContext, TerminalStatus, validate_execution_error
from ai.contracts import Count


Status = Literal[
    "pending", "preparing_context", "requesting_model", "executing_tool",
    "processing_evidence", "validating_response",
] | TerminalStatus
_TERMINAL = frozenset({"completed", "failed", "limit_reached", "cancelled"})
_EXITS = _TERMINAL - {"completed"}
_NEXT = {
    "pending": {"preparing_context"},
    "preparing_context": {"requesting_model"},
    "requesting_model": {"executing_tool", "validating_response"},
    "executing_tool": {"processing_evidence"},
    "processing_evidence": {"requesting_model", "validating_response"},
    "validating_response": {"requesting_model", "completed"},
}


class ExecutionLimits(AgentContract):
    model_rounds: Annotated[int, Field(gt=0)] = 5
    tool_calls: Count = 10
    transient_retries: Count = 1
    timeout_seconds: Annotated[float, Field(gt=0)] = 180.0


class ExecutionCounters(AgentContract):
    model_rounds: Count = 0
    tool_calls: Count = 0
    transient_retries: Count = 0
    elapsed_seconds: Annotated[float, Field(ge=0)] = 0.0


class RemainingBudget(AgentContract):
    model_rounds: Count
    tool_calls: Count
    transient_retries: Count
    seconds: Annotated[float, Field(ge=0)]


def _check_transition(previous, current):
    if previous in _TERMINAL:
        raise ValueError("A terminal execution cannot transition.")
    if current not in _NEXT[previous] | _EXITS:
        raise ValueError("Invalid agent execution transition.")


class ExecutionEvent(AgentContract):
    request_id: UUID
    sequence: Annotated[int, Field(gt=0)]
    previous_status: Status
    status: Status
    occurred_at: AwareDatetime
    counters: ExecutionCounters
    error: AgentError | None = None

    @model_validator(mode="after")
    def validate_event(self):
        _check_transition(self.previous_status, self.status)
        validate_execution_error(self.status, self.error)
        return self


class ExecutionState(AgentContract):
    context: ExecutionContext
    limits: ExecutionLimits = Field(default_factory=ExecutionLimits)
    counters: ExecutionCounters = Field(default_factory=ExecutionCounters)
    status: Status = "pending"
    sequence: Count = 0
    error: AgentError | None = None

    @model_validator(mode="after")
    def validate_snapshot(self):
        if (self.status == "pending") != (self.sequence == 0):
            raise ValueError("Sequence zero is reserved for a pending execution.")
        validate_execution_error(self.status, self.error)
        return self

    @property
    def terminal(self):
        return self.status in _TERMINAL

    @property
    def remaining(self):
        return RemainingBudget(
            model_rounds=max(0, self.limits.model_rounds - self.counters.model_rounds),
            tool_calls=max(0, self.limits.tool_calls - self.counters.tool_calls),
            transient_retries=max(0, self.limits.transient_retries - self.counters.transient_retries),
            seconds=max(0.0, self.limits.timeout_seconds - self.counters.elapsed_seconds),
        )

    def account(self, counters: ExecutionCounters):
        if self.terminal:
            raise ValueError("A terminal execution cannot change counters.")
        validated = ExecutionCounters.model_validate(counters)
        if any(getattr(validated, key) < value for key, value in self.counters.model_dump().items()):
            raise ValueError("Execution counters cannot decrease.")
        return self.model_copy(update={"counters": validated})

    def transition(self, status: Status, *, error: AgentError | None = None):
        _check_transition(self.status, status)
        event = ExecutionEvent(
            request_id=self.context.request_id, sequence=self.sequence + 1, previous_status=self.status,
            status=status, occurred_at=datetime.now(UTC), counters=self.counters, error=error,
        )
        return self.model_copy(update={"status": event.status, "sequence": event.sequence, "error": event.error}), event
