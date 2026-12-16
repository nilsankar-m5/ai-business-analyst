from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
from uuid import UUID, uuid4

import pytest

from ai.agent.context import ContextInput
from ai.agent.continuation import ContinuationPolicy
from ai.agent.memory import ConversationError, ConversationMemory
from ai.agent.orchestrator import AgentOrchestrator
from ai.agent.state import ExecutionLimits
from ai.contracts import ToolCall
from ai.exceptions import ProviderError
from test_agent_orchestrator import Connection, call, turn
from test_tool_executor import SOURCE, workspace


def setup(workspace, connection):
    storage, ctx, _ = workspace
    service = AgentOrchestrator(storage, connection)
    conversation = service.memory.create(ctx.project_id, ctx.dataset_id, "Synthetic sales")
    return service, ctx.model_copy(update={"conversation_id": UUID(conversation["id"])})


def clipped(text="", calls=(), reason="length"):
    return turn(*calls, answer=text).model_copy(update={"status": "incomplete", "finish_reason": reason})


def ask(service, context, question="Calculate mean revenue", **options):
    return service.run({"question": question}, context, validate_claims=False, **options)


def test_multi_turn_tool_evidence_assembly_and_reopen(workspace):
    storage, _, _ = workspace
    path = next(p for p in storage.root.rglob("*") if p.is_file() and p.read_bytes() == SOURCE)
    connection = Connection(turn(call()), turn(answer="Mean revenue was 150."), clipped(
        "Mean revenue was 150.\n\nStill being writ"), turn(answer="Mean revenue was 150. There were 4 rows."))
    service, ctx = setup(workspace, connection)
    first = ask(service, ctx)
    assert first.response.status == "completed" and first.continuations == 0
    follow = ctx.model_copy(update={"request_id": uuid4()})
    result = ask(service, follow, "Using the previous revenue result, explain the number of rows.")
    assert result.response.answer == "Mean revenue was 150.\n\nThere were 4 rows."
    assert result.continuations == 1 and result.state.counters.model_rounds == 2
    assert result.state.counters.tool_calls == 0 and result.claims_validated is False
    assert result.response.evidence == first.response.evidence
    ref, = result.response.evidence
    calc = service.executor.get_evidence(ctx, ref).evidence.calculation
    assert calc.values["columns"]["revenue"]["mean"] == 150 and calc.input_rows == 4
    assert "Still being writ" not in str(connection.requests[3][0])
    assert "completed_sections" in connection.requests[3][0][-1].content
    assert sha256(path.read_bytes()).digest() == sha256(SOURCE).digest()
    reopened = ConversationMemory(storage, service.executor)
    row, cp = reopened.get_checkpoint(ctx.project_id, ctx.conversation_id, follow.request_id)
    assert row["status"] == "completed" and cp.segments == ("Mean revenue was 150.", "There were 4 rows.")
    assert cp.evidence == (ref,) and cp.finish_reason == "length"
    history = reopened.history(ctx.project_id, ctx.conversation_id)
    assert [r["status"] for r in history] == ["submitted", "candidate", "submitted", "candidate"]
    assert len({r["id"] for r in history}) == 4
    assert [e.kind for e in result.activities if "continuation" in e.kind] == [
        "continuation_requested", "continuation_started", "continuation_completed",
    ]


def test_conversation_services_summary_scope_and_deletion(workspace):
    storage, _, _ = workspace
    service, ctx = setup(workspace, Connection(turn(call()), turn(answer="Candidate")))
    saved = ask(service, ctx)
    memory = ConversationMemory(storage, service.executor, history_bytes=256)
    memory.rename(ctx.project_id, ctx.conversation_id, "Reviewed sales")
    assert memory.get(ctx.project_id, ctx.conversation_id)["title"] == "Reviewed sales"
    memory.create(ctx.project_id, ctx.dataset_id, "Second")
    assert len(memory.list(ctx.project_id, limit=1, offset=1)) == 1
    secret = "sk-synthetic-example-credential"
    for num in range(12):
        memory.append(ctx, f"Question {num} revenue " + "context " * 14 + secret)
    retrieved = memory.retrieve(ctx, "revenue", ContextInput())
    assert retrieved.memory_summary and secret not in retrieved.model_dump_json()
    old = json.loads(retrieved.memory_summary)["derived_recent_entries_from_range"]
    memory.append(ctx, "Another question " + "context " * 30)
    updated = json.loads(memory.retrieve(ctx, "revenue", ContextInput()).memory_summary)
    assert updated["derived_recent_entries_from_range"][1] > old[1]
    rows = memory.history(ctx.project_id, ctx.conversation_id, limit=30)
    assert len(rows) == 15 and all(secret not in r["content"] for r in rows)
    other = storage.create_project("Other")["id"]
    with pytest.raises(ConversationError):
        memory.history(other, ctx.conversation_id)
    alternate = storage.import_dataset(ctx.project_id, BytesIO(b"revenue\n7\n"), "another.csv").dataset
    with pytest.raises(ConversationError):
        memory.append(ctx.model_copy(update={"version_id": alternate["active_version_id"]}), "Wrong scope")
    memory.delete(ctx.project_id, ctx.conversation_id)
    with closing(storage.connect()) as db:
        for table in ("agent_executions", "conversation_messages", "conversation_summaries"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
    assert service.executor.get_evidence(ctx, saved.response.evidence[0]) is not None


def test_append_and_execution_are_atomic(workspace, monkeypatch):
    storage, _, _ = workspace
    service, ctx = setup(workspace, Connection())
    original = service.memory._append

    def fail(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(service.memory, "_append", fail)
    with pytest.raises(RuntimeError, match="synthetic failure"):
        ask(service, ctx)
    assert service.memory.history(ctx.project_id, ctx.conversation_id) == []
    with closing(storage.connect()) as db:
        assert db.execute("SELECT count(*) FROM agent_executions").fetchone()[0] == 0


def test_historical_version_memories_do_not_promote_evidence(workspace):
    storage, _, _ = workspace
    connection = Connection(turn(call()), turn(answer="Older candidate"), turn(answer="New candidate"))
    service, ctx = setup(workspace, connection)
    older = ask(service, ctx)
    frame = storage.load_frame(ctx.project_id, ctx.dataset_id, ctx.version_id)
    frame.loc[0, "revenue"] = 800
    version = storage.save_version(ctx.project_id, ctx.dataset_id, ctx.version_id, frame)
    current = ctx.model_copy(update={"version_id": version["id"], "request_id": uuid4()})
    result = ask(service, current, "Revisit revenue with this version.")
    assert result.response.insufficient_evidence and not result.collected_evidence
    context, _ = connection.requests[-1]
    rendered = "".join(message.content for message in context)
    assert "historical_version" in rendered and ctx.version_id in rendered
    assert str(older.response.evidence[0].evidence_id) not in rendered


def test_structured_truncation_is_rebuilt_not_concatenated(workspace):
    connection = Connection(clipped('{"kind":"answer","answer":"unfinished'),
                            turn(answer='{"kind":"answer","answer":"Complete candidate"}'),
                            native="unsupported", structured="supported")
    service, ctx = setup(workspace, connection)
    result = ask(service, ctx)
    assert result.response.answer == "Complete candidate"
    assert result.state.counters.tool_calls == 0 and result.continuations == 1
    assert "unfinished" not in str(connection.requests[1][0])


def test_incomplete_tool_call_and_repeat_are_not_dispatched(workspace):
    malformed = ToolCall(name="descriptive_statistics", arguments='{"columns":')
    connection = Connection(turn(call()), clipped(calls=(malformed,)), turn(call()), turn(answer="Complete"))
    service, ctx = setup(workspace, connection)
    result = ask(service, ctx)
    assert result.response.status == "completed" and result.state.counters.tool_calls == 2
    assert len(result.collected_evidence) == 1
    assert [a.error.code for a in result.activities if a.kind == "tool_failed"] == ["repeated_tool"]
    assert all("invalid_tool_arguments" != a.error.code for a in result.activities if a.error)


@pytest.mark.parametrize(("limits", "count"), [(ExecutionLimits(model_rounds=1), 0), (ExecutionLimits(), 2)])
def test_continuation_limits(workspace, limits, count):
    connection = Connection(*[clipped()] * 3)
    service, ctx = setup(workspace, connection)
    result = ask(service, ctx, limits=limits)
    assert result.response.status == "limit_reached" and result.continuation_required
    assert result.continuations == count and len(connection.requests) == count + 1
    row, checkpoint = service.memory.get_checkpoint(ctx.project_id, ctx.conversation_id, ctx.request_id)
    assert row["status"] == "deferred" and checkpoint.continuations == count


@pytest.mark.parametrize("mode", ["interrupted", "unknown", "context"])
def test_unsafe_termination_defers_without_retry(workspace, mode):
    reply = ProviderError("ollama", "interrupted_stream") if mode == "interrupted" else clipped(reason="unknown")
    connection = Connection(reply, window=512 if mode == "context" else 32000)
    service, ctx = setup(workspace, connection)
    result = ask(service, ctx)
    assert result.continuation_required and result.continuations == 0
    _, cp = service.memory.get_checkpoint(ctx.project_id, ctx.conversation_id, ctx.request_id)
    assert cp.reason == ("context_limit" if mode == "context" else mode)


def test_resume_after_reopening_claims_lineage_once(workspace):
    storage, _, _ = workspace
    connection = Connection(clipped("A complete section.\n\nFragment"))
    service, ctx = setup(workspace, connection)
    result = ask(service, ctx, continuation_policy=ContinuationPolicy(max_requests=0))
    assert result.continuation_required
    connection = Connection(turn(answer="The remaining section."))
    restarted = AgentOrchestrator(storage, connection)
    new = ctx.model_copy(update={"request_id": uuid4()})
    resumed = restarted.resume(ctx.request_id, new, validate_claims=False)
    assert resumed.response.answer == "A complete section.\n\nThe remaining section."
    row, _ = restarted.memory.get_checkpoint(ctx.project_id, ctx.conversation_id, ctx.request_id)
    assert row["status"] == "claimed" and row["resumed_execution_id"] == str(new.request_id)
    with pytest.raises(ConversationError):
        restarted.resume(ctx.request_id, ctx.model_copy(update={"request_id": uuid4()}))
    restarted.memory.delete(ctx.project_id, ctx.conversation_id)
    with closing(storage.connect()) as db:
        assert db.execute("SELECT count(*) FROM continuation_checkpoints").fetchone()[0] == 0


def test_stale_checkpoint_and_scope_are_rejected(workspace):
    storage, _, _ = workspace
    service, ctx = setup(workspace, Connection(clipped(), turn(answer="unused")))
    ask(service, ctx, continuation_policy=ContinuationPolicy(max_requests=0))
    other = storage.create_project("Other")["id"]
    with pytest.raises(ConversationError):
        service.resume(ctx.request_id, ctx.model_copy(update={"request_id": uuid4(), "project_id": other}))
    path = next(p for p in storage.root.rglob("*") if p.is_file() and p.read_bytes() == SOURCE)
    path.write_bytes(b"tampered")
    with pytest.raises(ConversationError, match="integrity"):
        service.resume(ctx.request_id, ctx.model_copy(update={"request_id": uuid4()}))


@pytest.mark.parametrize("cancel", [True, False])
def test_continuation_stop_boundary(workspace, cancel):
    now = [0.]

    def final():
        now[0] = 2.
        return turn(answer="Late response")

    connection = Connection(clipped(), final)
    service, ctx = setup(workspace, connection)
    service.clock = lambda: now[0]
    result = ask(service, ctx, limits=ExecutionLimits(timeout_seconds=5 if cancel else 1),
                 cancelled=lambda: cancel and now[0] > 0)
    assert result.response.status == ("cancelled" if cancel else "limit_reached")
    assert result.continuation_required and result.response.answer is None


def test_cloud_gate_is_explicit_on_every_continuation(workspace):
    connection = Connection(clipped().model_copy(update={"provider": "openai"}), turn(
        answer="Candidate", provider="openai"), provider="openai")
    service, ctx = setup(workspace, connection)
    ctx = ctx.model_copy(update={"provider": "openai"})
    with pytest.raises(ValueError, match="authorization"):
        ask(service, ctx)
    assert not connection.requests
    allowed = ctx.model_copy(update={"cloud_authorized": True})
    assert ask(service, allowed).response.status == "completed"
    assert [options["allow_cloud"] for _, options in connection.requests] == [True, True]
    row, _ = service.memory.get_checkpoint(ctx.project_id, ctx.conversation_id, ctx.request_id)
    assert "cloud_authorized" not in row["payload"]
