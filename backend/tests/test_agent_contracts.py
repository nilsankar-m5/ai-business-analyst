from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from ai.agent.contracts import (AgentError, AgentRequest, AgentResponse, EvidenceReference, ExecutionContext,
                                ToolCallRequest, ToolDefinition, ToolExecutionResult)
from ai.agent.state import ExecutionCounters, ExecutionEvent, ExecutionLimits, ExecutionState
from analytics.contracts import AnalyticalResult, Calculation, Evidence


@pytest.fixture
def context():
    return ExecutionContext(request_id=uuid4(), project_id="1" * 32, dataset_id="2" * 32, version_id="3" * 32,
                            provider="ollama", model="synthetic-local")


def test_agent_input_cannot_supply_trusted_scope(context):
    assert AgentRequest(question="  What changed?  ").question == "What changed?"
    for question in (" ", "x" * 16_001):
        with pytest.raises(ValidationError):
            AgentRequest(question=question)
    with pytest.raises(ValidationError):
        AgentRequest(question="Analyze", provider="openai")
    for key in ("request_id", "project_id", "dataset_id", "version_id", "model", "provider"):
        with pytest.raises(ValidationError):
            ExecutionContext.model_validate(context.model_dump(exclude={key}))
    with pytest.raises(ValidationError, match="authorization"):
        ExecutionContext.model_validate({**context.model_dump(), "provider": "openai"})
    assert ExecutionContext.model_validate({**context.model_dump(), "provider": "openai", "cloud_authorized": True})
    with pytest.raises(ValidationError, match="frozen"):
        context.model = "different-model"


@pytest.mark.parametrize("overrides", [
    {"model_rounds": 0}, {"transient_retries": -1}, {"tool_calls": -1}, {"timeout_seconds": 0},
    {"timeout_seconds": float("inf")}, {"model_rounds": True},
])
def test_invalid_execution_limits(overrides):
    with pytest.raises(ValidationError):
        ExecutionLimits(**overrides)


def test_valid_phase_path_and_read_only_budget(context):
    start = ExecutionState(context=context)
    assert start.limits.model_dump() == {"model_rounds": 5, "tool_calls": 10, "transient_retries": 1,
                                        "timeout_seconds": 180}
    state, preparation = start.transition("preparing_context")
    assert start.status == "pending" and preparation.request_id == context.request_id
    for index, phase in enumerate(("requesting_model", "executing_tool", "processing_evidence", "requesting_model",
                                  "validating_response", "requesting_model", "validating_response", "completed"), 2):
        previous = state
        state, event = state.transition(phase)
        assert event.previous_status == previous.status and event.status == phase and event.sequence == index
        assert event.occurred_at.tzinfo is not None
        assert ExecutionEvent.model_validate_json(event.model_dump_json()) == event
    assert state.terminal and ExecutionState.model_validate_json(state.model_dump_json()) == state

    accounted = start.account(ExecutionCounters(model_rounds=2, tool_calls=3, transient_retries=1, elapsed_seconds=12))
    assert accounted.remaining.model_dump() == {"model_rounds": 3, "tool_calls": 7, "transient_retries": 0, "seconds": 168}
    exceeded = accounted.account(ExecutionCounters(model_rounds=7, tool_calls=11, transient_retries=2, elapsed_seconds=181))
    assert all(value == 0 for value in exceeded.remaining.model_dump().values())
    assert exceeded.status == "pending"
    with pytest.raises(ValueError, match="decrease"):
        exceeded.account(accounted.counters)
    with pytest.raises(ValueError, match="terminal"):
        state.account(ExecutionCounters())


@pytest.mark.parametrize(("phase", "error"), [
    ("failed", AgentError(code="tool_error")), ("limit_reached", AgentError(code="limit_reached")), ("cancelled", None),
])
def test_terminal_protection(context, phase, error):
    state, _ = ExecutionState(context=context).transition(phase, error=error)
    assert state.terminal
    for destination in ("requesting_model", "cancelled", phase):
        with pytest.raises(ValueError, match="terminal"):
            state.transition(destination)


def test_invalid_phase_jump_and_missing_terminal_error(context):
    initial = ExecutionState(context=context)
    with pytest.raises(ValueError, match="Invalid agent execution transition"):
        initial.transition("executing_tool")
    with pytest.raises(ValidationError, match="requires a failure error"):
        initial.transition("failed")
    with pytest.raises(ValidationError, match="requires a limit error"):
        initial.transition("limit_reached", error=AgentError(code="internal_error"))
    with pytest.raises(ValidationError, match="Sequence zero"):
        ExecutionState(context=context, status="completed")
    with pytest.raises(ValidationError):
        ExecutionCounters(elapsed_seconds=-1)


def test_tool_declaration_and_untrusted_tool_proposal(context):
    declaration = {"name": "summarize", "parameters": {"type": "object"}}
    assert ToolDefinition(**declaration).read_only
    for value in (False, 1):
        with pytest.raises(ValidationError):
            ToolDefinition(**declaration, read_only=value)
    id_ = uuid4()
    proposal = ToolCallRequest(call_id=id_, name="summarize", arguments={"columns": ["revenue"]})
    assert proposal.arguments == {"columns": ["revenue"]}
    for extra in ({"version_id": context.version_id}, {"provider": "openai"}, {"context": context.model_dump()}):
        with pytest.raises(ValidationError):
            ToolCallRequest.model_validate({**proposal.model_dump(), **extra})
    with pytest.raises(ValidationError):
        ToolCallRequest(call_id=id_, name="summarize", arguments={"amount": float("inf")})
    with pytest.raises(ValidationError):
        ToolCallRequest(call_id=id_, name="summarize", arguments={"text": "é" * 70_000})
    with pytest.raises(ValidationError):
        ToolExecutionResult(call_id=id_, status="failed", data={"value": 1}, error=AgentError(code="tool_error"))


def test_evidence_conversion_scope_and_integrity(context):
    sha = "b" * 64
    result_id, evidence_id = uuid4(), uuid4()
    calculation = Calculation(
        status="ok", project_id=context.project_id, dataset_id=context.dataset_id, version_id=context.version_id,
        version_sha256=sha, operation="statistics", formula_id="descriptive_summary", method="summary",
        input_columns=["revenue"], filters=[], parameters={}, units={}, values={"mean": 42},
        observations={}, input_rows=2, selected_rows=2,
    )
    evidence = Evidence(id=evidence_id, result_id=result_id, generated_at=datetime.now(UTC), calculation=calculation)
    reference = EvidenceReference.from_analytics(AnalyticalResult(id=result_id, evidence=evidence))
    assert reference.evidence_id == evidence_id and reference.result_id == result_id
    with pytest.raises(ValueError, match="supplied analytical result"):
        EvidenceReference.from_analytics(AnalyticalResult(id=uuid4(), evidence=evidence))
    answer = AgentResponse(context=context, status="completed", answer="Mean revenue was 42.", evidence=(reference,))
    assert AgentResponse.model_validate_json(answer.model_dump_json()) == answer
    for field in ("project_id", "dataset_id", "version_id"):
        with pytest.raises(ValidationError, match="trusted execution scope"):
            AgentResponse(context=context, status="completed", answer="Mean revenue was 42.",
                          evidence=(reference.model_copy(update={field: "f" * 32}),))
    with pytest.raises(ValidationError, match="integrity reference"):
        AgentResponse(context=context, status="completed", answer="Mean revenue was 42.", evidence=(
            reference, reference.model_copy(update={"version_sha256": "c" * 64, "evidence_id": uuid4()}),
        ))
    with pytest.raises(ValidationError, match="unique"):
        AgentResponse(context=context, status="completed", answer="Duplicate.", evidence=(reference, reference))
    with pytest.raises(ValidationError):
        EvidenceReference.model_validate({**reference.model_dump(), "version_sha256": "unexpected"})
    with pytest.raises(ValidationError, match="explicit evidence shortfall"):
        AgentResponse(context=context, status="completed", answer="Mean revenue was 42.")
    assert AgentResponse(context=context, status="completed", answer="Insufficient data.", insufficient_evidence=True)


def test_normalized_errors_do_not_accept_raw_diagnostics(context):
    error = AgentError(code="provider_error", provider_code="authentication_failure")
    assert AgentError.model_validate_json(error.model_dump_json()) == error
    with pytest.raises(ValidationError, match="normalized message") as rejected:
        AgentError(code="provider_error", message="raw synthetic credential and private path")
    assert "raw synthetic credential" not in str(rejected.value)
    with pytest.raises(ValidationError):
        AgentError(code="tool_error", provider_code="authentication_failure")
    response = AgentResponse(context=context, status="failed", error=error)
    assert response.answer is None and "provider could not complete" in response.model_dump_json()
    with pytest.raises(ValidationError):
        AgentResponse(context=context, status="failed", answer="Unverified answer.", error=error)
