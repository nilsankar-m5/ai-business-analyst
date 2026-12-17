"""Bounded process-local progress feeds for persisted executions."""

from collections import OrderedDict
from contextlib import contextmanager
from threading import Condition, Event, Lock, Thread

from api.sse import encode_event


TERMINAL = {"completed", "failed", "limit_reached", "cancelled"}
_PROGRESS = {
    "accepted", "context_preparing", "context_prepared", "model_started", "tool_requested",
    "tool_started", "tool_completed", "tool_failed", "evidence_collected", "checkpoint_created",
    "continuation_started", "continuation_deferred", "continuation_limit_reached",
    "validation_started", "correction_started",
}


class AgentJob:
    def __init__(self, scope):
        self.scope = scope
        self.condition = Condition()
        self.cancel = Event()
        self.history = []
        self.status = "running"

    def _emit(self, kind, data):
        self.history.append((kind, {"sequence": len(self.history) + 1, **data}))
        self.condition.notify_all()

    def observe(self, item):
        if item.kind in _PROGRESS:
            with self.condition:
                self._emit(item.kind, {"tool": item.tool, "error": item.error.code if item.error else None})

    def stop(self):
        with self.condition:
            if self.status == "running" and not self.cancel.is_set():
                self.cancel.set()
                self._emit("cancellation_requested", {})

    def snapshot(self):
        with self.condition:
            return self.status, self.cancel.is_set()

    def execute(self, invoke):
        try:
            result = invoke(self)
        except Exception:
            status = "failed"
            error = "agent_execution_failed"
            validation = False
        else:
            status = result.response.status
            error = result.response.error.code if result.response.error else None
            validation = result.validation is not None
        with self.condition:
            if validation:
                self._emit("validated_response_available", {})
            self._emit(status, {"error": error})
            self.status = status

    def stream(self):
        offset = 0
        scope = self.scope
        while True:
            with self.condition:
                if offset >= len(self.history) and self.status == "running":
                    self.condition.wait(10)
                batch = self.history[offset:]
                finished = self.status in TERMINAL
            for kind, data in batch:
                yield encode_event(kind, str(scope.request_id), scope.provider, scope.model, data)
            offset += len(batch)
            if finished:
                return
            if not batch:
                yield b": waiting\n\n"


class AgentJobs:
    def __init__(self):
        self.lock = Lock()
        self.entries = OrderedDict()
        self.reserved = False

    def active(self, conversation_id=None):
        return (conversation_id is None and self.reserved) or any(job.snapshot()[0] == "running" and (
            conversation_id is None or job.scope.conversation_id == conversation_id
        ) for job in self.entries.values())

    @contextmanager
    def reserve(self):
        with self.lock:
            admitted = not self.active()
            if admitted:
                self.reserved = True
        try:
            yield admitted
        finally:
            if admitted:
                with self.lock:
                    self.reserved = False

    def start(self, job, invoke):
        # Callers hold the admission lock through scope validation and job registration.
        while len(self.entries) >= 32:
            old, _ = self.entries.popitem(last=False)
            if old == job.scope.request_id:
                raise ValueError("Duplicate execution.")
        self.entries[job.scope.request_id] = job
        try:
            Thread(target=job.execute, args=(invoke,), daemon=True, name="analytical-agent").start()
        except RuntimeError:
            self.entries.pop(job.scope.request_id, None)
            raise

    def remove_conversation(self, conversation_id):
        for id_, job in list(self.entries.items()):
            if job.scope.conversation_id == conversation_id:
                del self.entries[id_]
