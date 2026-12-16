"""Local conversation lifecycle and scoped checkpoint recovery."""

from contextlib import closing
import json
import re
from uuid import uuid4

from ai.agent.context import ContextInput, HistoryItem, compact
from ai.agent.continuation import Checkpoint
from ai.agent.contracts import AgentRequest, EvidenceReference, ExecutionContext
from database.migrations import write_transaction
from database.repositories import conversations as repo
from services.import_validation import ImportValidationError


class ConversationError(ValueError):
    """Safe conversation service diagnostic."""


# Recognizable credential formats and explicitly labelled secrets are removed.
# Callers pass message content only; connection settings and credentials are never inputs.
_SECRET = re.compile(
    r"(?i)\b(?:sk-[a-z0-9_-]{8,}|(?:bearer\s+|(?:api[ _-]?key|password|secret|access[ _-]?token)[\"']?\s*[:=]\s*)[\"']?[^\s,;\"']+)"
)


def safe_text(text):
    return _SECRET.sub("[credential removed]", text)


def bounded_text(text, size):
    return safe_text(text).encode("utf-8")[:size].decode("utf-8", errors="ignore")


class ConversationMemory:
    def __init__(self, storage, executor, *, history_bytes=4000):
        if not 256 <= history_bytes <= 12000:
            raise ConversationError("Invalid history allocation.")
        self.storage, self.executor, self.history_bytes = storage, executor, history_bytes

    def _conversation(self, db, project, id_):
        row = repo.get(db, project, str(id_))
        if row is None:
            raise ConversationError("Conversation unavailable.")
        return row

    def _scope(self, db, context):
        row = self._conversation(db, context.project_id, context.conversation_id)
        if row["dataset_id"] != context.dataset_id:
            raise ConversationError("Conversation scope unavailable.")
        version = db.execute("SELECT * FROM dataset_versions WHERE dataset_id=? AND id=?",
                             (context.dataset_id, context.version_id)).fetchone()
        if version is None:
            raise ConversationError("Conversation version unavailable.")
        return version

    def create(self, project_id, dataset_id, title):
        title = safe_text(title).strip()
        if not 1 <= len(title) <= 200:
            raise ConversationError("Invalid conversation title.")
        id_ = str(uuid4())
        with closing(self.storage.connect()) as db, write_transaction(db):
            if not db.execute("SELECT 1 FROM datasets WHERE project_id=? AND id=?", (project_id, dataset_id)).fetchone():
                raise ConversationError("Conversation dataset unavailable.")
            db.execute("INSERT INTO conversations(id,project_id,dataset_id,title) VALUES (?,?,?,?)",
                       (id_, project_id, dataset_id, title))
            return dict(self._conversation(db, project_id, id_))

    def get(self, project_id, conversation_id):
        with closing(self.storage.connect()) as db:
            return dict(self._conversation(db, project_id, conversation_id))

    def list(self, project_id, *, limit=20, offset=0):
        if not 1 <= limit <= 100 or offset < 0:
            raise ConversationError("Invalid conversation page.")
        with closing(self.storage.connect()) as db:
            return [dict(row) for row in repo.list_page(db, project_id, limit, offset)]

    def rename(self, project_id, conversation_id, title):
        title = safe_text(title).strip()
        if not 1 <= len(title) <= 200:
            raise ConversationError("Invalid conversation title.")
        with closing(self.storage.connect()) as db, write_transaction(db):
            self._conversation(db, project_id, conversation_id)
            db.execute("UPDATE conversations SET title=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                       (title, str(conversation_id)))

    def delete(self, project_id, conversation_id):
        with closing(self.storage.connect()) as db, write_transaction(db):
            self._conversation(db, project_id, conversation_id)
            db.execute("DELETE FROM conversations WHERE id=?", (str(conversation_id),))

    def _append(self, db, ctx, role, status, content, refs=(), execution=None):
        id_ = str(uuid4())
        content = safe_text(content).strip()
        if not 1 <= len(content) <= 64000:
            raise ConversationError("Invalid conversation content.")
        db.execute("""
            INSERT INTO conversation_messages(id,conversation_id,version_id,execution_id,role,status,content,evidence)
            VALUES (?,?,?,?,?,?,?,?)
        """, (id_, str(ctx.conversation_id), ctx.version_id, execution, role, status, content,
              compact([ref.model_dump(mode="json") for ref in refs])))
        db.execute("UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?", (str(ctx.conversation_id),))
        return id_

    def append(self, context, content):
        with closing(self.storage.connect()) as db, write_transaction(db):
            self._scope(db, context)
            return self._append(db, context, "user", "submitted", content)

    def history(self, project_id, conversation_id, *, limit=20, before=None):
        if not 1 <= limit <= 100:
            raise ConversationError("Invalid message page.")
        with closing(self.storage.connect()) as db:
            self._conversation(db, project_id, conversation_id)
            return [dict(row) for row in reversed(repo.messages(db, str(conversation_id), limit, before=before))]

    def begin(self, ctx, question):
        with closing(self.storage.connect()) as db, write_transaction(db):
            version = self._scope(db, ctx)
            id_ = str(ctx.request_id)
            if db.execute("SELECT 1 FROM agent_executions WHERE id=?", (id_,)).fetchone():
                raise ConversationError("Execution already exists.")
            self._insert_execution(db, ctx)
            self._append(db, ctx, "user", "submitted", question, execution=id_)
            return version["sha256"]

    def _insert_execution(self, db, ctx):
        db.execute("""
            INSERT INTO agent_executions(id,conversation_id,project_id,dataset_id,version_id,status)
            VALUES (?,?,?,?,?,'running')
        """, (str(ctx.request_id), str(ctx.conversation_id), ctx.project_id, ctx.dataset_id, ctx.version_id))

    def retrieve(self, ctx, question, supplied, *, validated_only=False):
        with closing(self.storage.connect()) as db, write_transaction(db):
            self._scope(db, ctx)
            id_ = str(ctx.conversation_id)
            rows = [row for row in repo.messages(db, id_, 25)
                    if row["execution_id"] != str(ctx.request_id)]
            size = 0
            recent = []
            for row in rows:
                size += len(row["content"].encode())
                if size > self.history_bytes or len(recent) == 8:
                    break
                recent.append(row)
            older = rows[len(recent):]
            summary_row = db.execute("SELECT * FROM conversation_summaries WHERE conversation_id=?", (id_,)).fetchone()
            summary = json.loads(summary_row["content"]) if summary_row else None
            if older:
                summary = self._summarize(db, id_, older[0]["sequence"], summary_row, summary)
        words = set(re.findall(r"\w+", question.casefold()))
        selected = {row["sequence"]: row for row in recent}
        matches = [row for row in older if row["role"] == "user"
                   and words.intersection(re.findall(r"\w+", row["content"].casefold()))]
        selected.update((row["sequence"], row) for row in matches[:2])
        history = []
        references = {ref.evidence_id: ref for ref in supplied.existing_evidence}
        for row in sorted(selected.values(), key=lambda row: row["sequence"]):
            if validated_only and row["status"] in {"candidate", "incomplete"}:
                continue
            history.append(HistoryItem(role=row["role"], content=compact({
                "version": row["version_id"], "historical_version": row["version_id"] != ctx.version_id,
                "status": row["status"], "text": bounded_text(row["content"], 900),
            })))
        for row in sorted(selected.values(), key=lambda row: row["sequence"], reverse=True):
            if row["version_id"] == ctx.version_id and (
                row["status"] == "validated" or not validated_only and row["status"] == "candidate"
            ):
                for value in json.loads(row["evidence"]):
                    ref = EvidenceReference.model_validate_json(compact(value))
                    references.setdefault(ref.evidence_id, ref)
        return ContextInput(business_context=supplied.business_context,
                            history=(*supplied.history, *history)[-12:],
                            existing_evidence=tuple(references.values())[:5],
                            memory_summary=compact(summary) if summary else "")

    def _summarize(self, db, conversation_id, last, previous, summary):
        first = db.execute("SELECT MIN(sequence) FROM conversation_messages WHERE conversation_id=?",
                           (conversation_id,)).fetchone()[0]
        if previous and previous["last_sequence"] >= last:
            return summary
        rows = db.execute("""
            SELECT m.*, NOT EXISTS (
                SELECT 1 FROM conversation_messages a WHERE a.conversation_id=m.conversation_id
                AND a.execution_id=m.execution_id AND a.status IN ('candidate','validated')
            ) AS outstanding
            FROM conversation_messages m WHERE m.conversation_id=? AND m.sequence<=?
            ORDER BY m.sequence DESC LIMIT 25
        """, (conversation_id, last)).fetchall()
        questions = [{"sequence": row["sequence"], "version": row["version_id"],
                      "question_or_requirement": bounded_text(row["content"], 150),
                      "no_recorded_candidate": bool(row["outstanding"])}
                     for row in rows if row["role"] == "user"][:4]
        refs = [ref for row in rows if row["role"] == "assistant" for ref in json.loads(row["evidence"])][:3]
        result = {"derived_recent_entries_from_range": [first, last],
                  "prior_user_requests": list(reversed(questions)), "historical_reference_only": refs}
        db.execute("""
            INSERT INTO conversation_summaries(conversation_id,first_sequence,last_sequence,content)
            VALUES (?,?,?,?) ON CONFLICT(conversation_id) DO UPDATE SET
                first_sequence=excluded.first_sequence,last_sequence=excluded.last_sequence,
                content=excluded.content,updated_at=CURRENT_TIMESTAMP
        """, (conversation_id, first, last, compact(result)))
        return result

    def save_checkpoint(self, checkpoint, revision):
        ctx = checkpoint.context
        payload = checkpoint.model_dump_json()
        with closing(self.storage.connect()) as db, write_transaction(db):
            self._scope(db, ctx)
            if revision == 0:
                db.execute("""
                    INSERT INTO continuation_checkpoints(execution_id,conversation_id,version_id,status,payload)
                    VALUES (?,?,?,'pending',?)
                """, (str(ctx.request_id), str(ctx.conversation_id), ctx.version_id, payload))
            elif db.execute("""
                UPDATE continuation_checkpoints SET payload=?,revision=revision+1
                WHERE execution_id=? AND conversation_id=? AND revision=? AND status='pending'
            """, (payload, str(ctx.request_id), str(ctx.conversation_id), revision)).rowcount != 1:
                raise ConversationError("Checkpoint update conflict.")
        return revision + 1

    def finish(self, run, checkpoint, *, candidate=None):
        ctx = run.state.context
        id_, conversation = str(ctx.request_id), str(ctx.conversation_id)
        with closing(self.storage.connect()) as db, write_transaction(db):
            self._scope(db, ctx)
            outcome = compact({"counters": run.state.counters.model_dump(), "usage": run.usage.model_dump(),
                               "provider": ctx.provider, "model": ctx.model, "continuations": run.continuations,
                               "continuation_required": run.continuation_required,
                               "estimated_input_tokens": sum(b.estimated_input for b in run.budgets),
                               "answer": run.response.answer if run.validation else None,
                               "validation": run.validation.model_dump(mode="json") if run.validation else None,
                               "error": run.response.error.model_dump() if run.response.error else None})
            if db.execute("UPDATE agent_executions SET status=?,outcome=? WHERE id=? AND status='running'",
                          (run.response.status, outcome, id_)).rowcount != 1:
                raise ConversationError("Execution update conflict.")
            if checkpoint:
                status = "completed" if run.response.status == "completed" else "deferred"
                db.execute("""
                    UPDATE continuation_checkpoints SET status=?,payload=?,revision=revision+1
                    WHERE execution_id=? AND conversation_id=? AND status='pending'
                """, (status, checkpoint.model_dump_json(), id_, conversation))
            if run.validation:
                if candidate:
                    self._append(db, ctx, "assistant", "candidate", bounded_text(candidate, 16000),
                                 run.collected_evidence, id_)
                if run.claims_validated:
                    self._append(db, ctx, "assistant", "validated", run.response.answer, run.response.evidence, id_)
            elif run.response.answer:
                self._append(db, ctx, "assistant", "candidate", run.response.answer, run.response.evidence, id_)
            elif checkpoint and checkpoint.segments:
                self._append(db, ctx, "assistant", "incomplete", "\n\n".join(checkpoint.segments),
                             checkpoint.evidence, id_)

    def get_checkpoint(self, project, conversation_id, execution_id):
        with closing(self.storage.connect()) as db:
            self._conversation(db, project, conversation_id)
            row = repo.checkpoint(db, str(conversation_id), str(execution_id))
            if row is None:
                raise ConversationError("Continuation checkpoint unavailable.")
            return dict(row), Checkpoint.model_validate_json(row["payload"])

    def prepare_resume(self, previous_id, ctx, connection, limits):
        """Claim a checkpoint for a caller-authorized execution without generating."""
        ctx = ExecutionContext.model_validate(ctx.model_dump())
        if limits.model_rounds < 1 or limits.timeout_seconds < 0.1:
            raise ConversationError("Resume budget unavailable.")
        row, saved = self.get_checkpoint(ctx.project_id, ctx.conversation_id, previous_id)
        original = saved.context
        if (ctx.project_id, ctx.dataset_id, ctx.version_id, ctx.provider, ctx.model) != (
            original.project_id, original.dataset_id, original.version_id, original.provider, original.model
        ) or ctx.request_id == original.request_id:
            raise ConversationError("Resume scope unavailable.")
        status = connection.status()
        model = status.selection.selected if status.selection else None
        if status.state != "connected" or not model or (status.provider, model.id) != (ctx.provider, ctx.model) or (
            model.capabilities.tool_calling != "supported" and model.capabilities.structured_output != "supported"
        ):
            raise ConversationError("Resume model unavailable.")
        try:
            version = self.storage.get_version(ctx.project_id, ctx.dataset_id, ctx.version_id)
            if saved.version_sha256 != version["sha256"] or any(
                self.executor.get_evidence(ctx, ref) is None for ref in saved.evidence
            ):
                raise ConversationError("Resume evidence or version is stale.")
            self.storage.load_frame(ctx.project_id, ctx.dataset_id, ctx.version_id)
        except (ImportValidationError, OSError) as error:
            raise ConversationError("Resume dataset integrity could not be verified.") from error
        with closing(self.storage.connect()) as db, write_transaction(db):
            self._scope(db, ctx)
            if row["status"] == "pending":
                raise ConversationError("Checkpoint is still pending and cannot be claimed.")
            if row["status"] != "deferred":
                raise ConversationError("Checkpoint cannot be resumed.")
            self._insert_execution(db, ctx)
            if db.execute("""
                UPDATE continuation_checkpoints SET status='claimed',resumed_execution_id=?,revision=revision+1
                WHERE execution_id=? AND conversation_id=? AND revision=? AND status='deferred'
            """, (str(ctx.request_id), str(previous_id), str(ctx.conversation_id), row["revision"])).rowcount != 1:
                raise ConversationError("Checkpoint claim conflict.")
            self._append(db, ctx, "user", "submitted", saved.objective, execution=str(ctx.request_id))
        return AgentRequest(question=saved.objective), saved
