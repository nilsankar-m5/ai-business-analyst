"""Exclusive workspace reset with a SQLite resume journal and a bounded file scope."""

from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import re
import sqlite3
from threading import Lock
from time import monotonic
from typing import Literal
from uuid import uuid4

from werkzeug.wsgi import ClosingIterator

from database.migrations import write_transaction
from services.import_validation import ImportValidationError
from services.managed_storage import (
    _CACHE_NAME, _directory_chain, _entries, _fingerprint, _metadata, _regular,
)

Operation = Literal["workspace", "factory"]
TABLES = (
    "continuation_checkpoints", "conversation_messages", "conversation_summaries",
    "agent_executions", "conversations", "executive_reports", "business_intelligence_results",
    "analytical_results", "dataset_columns", "dataset_versions", "datasets", "projects",
)
FOLDERS = {
    ("datasets", "original"): re.compile(r"(?:source\.(?:csv|xlsx)|\.source\.(?:csv|xlsx)\.pending)\Z"),
    ("datasets", "processed"): re.compile(r"(?:[0-9a-f]{32}\.parquet|\.[0-9a-f]{32}\.parquet\.pending)\Z"),
    ("cache", "disposable"): _CACHE_NAME,
}
FACTORY_FOLDERS = {
    ("run",): re.compile(r"(?:backend|frontend|supervisor)\.log\Z"),
    ("logs",): re.compile(r"[A-Za-z0-9_-]+\.log(?:\.[0-9]+)?\Z"),
    ("credentials",): re.compile(r"(?:openai\.dpapi|\.credential-[A-Za-z0-9_-]+)\Z"),
}
IDENTIFIER = re.compile(r"[0-9a-f]{32}\Z")
TTL = 120
MAX_FILES = 100_000

WORKSPACE_SCOPE = [
    "Projects, imported CSV and Excel copies, and processed dataset versions",
    "Analytical results and evidence, BI findings, conversations and memory, executions and checkpoints",
    "Saved executive reports and disposable scratch cache",
]
SCOPE = {
    "workspace": WORKSPACE_SCOPE,
    "factory": [
        *WORKSPACE_SCOPE,
        "Saved application preferences and AI configuration",
        "Managed AI credentials and runtime logs",
    ],
}


CONTROL_PATHS = {
    "/api/v1/settings/reset", "/api/v1/settings/reset/preview", "/api/v1/settings/reset/execute",
    "/api/v1/health",
}


def protect_requests(application, reset):
    def guarded(environ, start_response):
        path = environ["PATH_INFO"]
        if path in CONTROL_PATHS or environ["REQUEST_METHOD"] == "OPTIONS":
            return application(environ, start_response)
        try:
            reset.admit()
        except ImportValidationError as error:
            response = application_reset_response(error, environ.get("HTTP_ORIGIN"))
            return response(environ, start_response)
        try:
            return ClosingIterator(application(environ, start_response), reset.release)
        except BaseException:
            reset.release()
            raise
    return guarded


def application_reset_response(error, origin):
    from werkzeug.wrappers import Response

    response = Response(json.dumps(error.response()), status=error.status, mimetype="application/json")
    response.headers["Cache-Control"] = "no-store"
    if origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"
    return response


def _open_managed_file(path, descriptor, name, *, create=False):
    if descriptor is not None:
        flags = os.O_RDWR | os.O_NOFOLLOW | (os.O_CREAT if create else 0)
        return os.open(name, flags, 0o600, dir_fd=descriptor)

    import msvcrt
    from ctypes import WinDLL, wintypes

    kernel = WinDLL("kernel32", use_last_error=True)
    create_file = kernel.CreateFileW
    create_file.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    create_file.restype = wintypes.HANDLE
    # OPEN_REPARSE_POINT and OPEN_ALWAYS/OPEN_EXISTING, with no delete sharing on the lock.
    handle = create_file(str(path / name), 0xC0000000, 3 if create else 7, None,
                         4 if create else 3, 0x00200000, None)
    if handle in (None, wintypes.HANDLE(-1).value):
        raise OSError("Managed file could not be opened without following links.")
    try:
        return msvcrt.open_osfhandle(handle, os.O_RDWR)
    except OSError:
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle(handle)
        raise


def own_storage(root):
    """Keep a cross-process platform lock for the lifetime of this API instance."""
    with _directory_chain(root) as directory:
        descriptor = _open_managed_file(root, directory, ".api-instance.lock", create=True)
        handle = os.fdopen(descriptor, "r+b")
        try:
            if not _regular(os.fstat(handle.fileno())):
                raise OSError("Unsafe application instance lock.")
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return handle
        except BaseException:
            handle.close()
            raise


def blocked(code, message, status=409):
    return ImportValidationError(code, message, status)


class ApplicationReset:
    def __init__(self, root, connect, manager, jobs, *, database_name, clock=monotonic):
        self.root = Path(os.path.abspath(root))
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.(?:db|sqlite|sqlite3)", database_name):
            raise ValueError("Invalid reset database name.")
        self.database_name = database_name
        self.connect, self.manager, self.jobs, self.clock = connect, manager, jobs, clock
        self.lock = Lock()
        self.active_requests = 0
        self.exclusive = False
        self.plan = None
        with closing(connect()) as db:
            self.pending = self._pending(db) is not None

    @staticmethod
    def _pending(db):
        return db.execute("SELECT operation, manifest FROM pending_application_reset WHERE id = 1").fetchone()

    def admit(self):
        with self.lock:
            if self.exclusive or self.pending:
                raise blocked("RESET_BLOCKED", "Housekeeping recovery or reset is in progress. Open Settings → Housekeeping.", 503)
            self.active_requests += 1

    def release(self):
        with self.lock:
            self.active_requests -= 1

    def status(self):
        with self.lock:
            if self.exclusive:
                return {"pending": None, "busy": True, "revision": None}
            with closing(self.connect()) as db:
                row = self._pending(db)
                revision = db.execute("SELECT revision FROM application_reset_revision WHERE id = 1").fetchone()[0]
            return {"pending": row[0] if row else None, "busy": False, "revision": revision}

    def preview(self, operation: Operation):
        with self.lock:
            if self.exclusive:
                raise blocked("RESET_BUSY", "A reset is running. Try again when it finishes.")
            with closing(self.connect()) as db:
                row = self._pending(db)
            if row and row[0] != operation:
                raise blocked("RESET_RECOVERY_REQUIRED", "Resume the interrupted reset before selecting another operation.")
            token = uuid4()
            self.plan = (operation, token, self.clock() + TTL)
            return {"confirmation_id": str(token), "expires_in_seconds": TTL, "scope": SCOPE[operation],
                    "resuming": row is not None}

    def execute(self, operation: Operation, token):
        with self.lock, self.jobs.lock:
            if self.exclusive or self.active_requests or self.jobs.active():
                raise blocked("RESET_BUSY", "Wait for active application operations to finish, then retry.")
            plan = self.plan
            if not plan or plan[0:2] != (operation, token):
                raise blocked("RESET_CONFIRMATION", "Open a new preview for this reset.", 422)
            self.plan = None
            if self.clock() >= plan[2]:
                raise blocked("RESET_CONFIRMATION", "The reset confirmation expired. Open a new preview.", 422)
            self.exclusive = True
        try:
            return self._run(operation)
        finally:
            with self.lock:
                self.exclusive = False

    def recover(self):
        """Attempt restart recovery before accepting application traffic."""
        if not self.pending:
            return
        with closing(self.connect()) as db:
            operation = self._pending(db)[0]
        self._run(operation)

    def _run(self, operation):
        try:
            with self._database() as db:
                with write_transaction(db):
                    row = self._pending(db)
                    if row and row[0] != operation:
                        raise blocked("RESET_RECOVERY_REQUIRED", "Resume the interrupted reset first.")
                    if not row:
                        self._validate_dataset_keys(db)
                        manifest = self._scan(operation)
                        db.execute("INSERT INTO pending_application_reset VALUES (1, ?, ?)",
                                   (operation, json.dumps(manifest)))
                    self.pending = True
                with write_transaction(db):
                    row = self._pending(db)
                    if row is None or row[0] != operation:
                        raise blocked("RESET_RECOVERY_REQUIRED", "The reset journal changed. Reload Housekeeping.")
                    manifest = json.loads(row[1])
                    for table in TABLES:
                        db.execute(f"DELETE FROM {table}")
                    if operation == "factory":
                        db.execute("DELETE FROM application_preferences")
                        db.execute("DELETE FROM ai_connection_preferences")
                    if db.execute("PRAGMA foreign_key_check").fetchone():
                        raise sqlite3.IntegrityError("Reset would violate database relationships.")
                    for parts, fingerprint in manifest:
                        self._delete(operation, parts, fingerprint)
                    db.execute("UPDATE application_reset_revision SET revision = revision + 1 WHERE id = 1")
                    db.execute("DELETE FROM pending_application_reset")
                    if operation == "factory":
                        self.manager.reset_configuration()
                    with self.jobs.lock:
                        self.jobs.entries.clear()
                self.pending = False
                return {"operation": operation, "completed": True}
        except (OSError, ValueError) as error:
            if isinstance(error, ImportValidationError):
                raise
            self._failure()
        except sqlite3.Error:
            self._failure()

    @contextmanager
    def _database(self):
        directory = self.root / "database"
        primary = self.database_name
        with _directory_chain(directory) as descriptor:
            for name in (primary, *(primary + suffix for suffix in ("-wal", "-shm", "-journal"))):
                try:
                    info = _metadata(directory, descriptor, name)
                except FileNotFoundError:
                    if name != primary:
                        continue
                    raise
                if not _regular(info):
                    raise OSError("Unsafe reset database file.")
            with closing(self.connect()) as db:
                database = Path(db.execute("PRAGMA database_list").fetchone()[2])
                if database != directory / primary:
                    raise OSError("Reset database is outside managed storage.")
                yield db

    def _failure(self):
        if self.pending:
            raise blocked(
                "RESET_INCOMPLETE",
                "The reset did not complete. Some managed files may already be removed. "
                "Close any locking applications or restore storage access, then resume in Housekeeping.", 503,
            ) from None
        raise blocked("RESET_UNSAFE_STORAGE", "Storage could not be validated. No deletion was started.", 422) from None

    @staticmethod
    def _validate_dataset_keys(db):
        rows = db.execute("""
            SELECT 'original', source_key FROM datasets
            UNION ALL
            SELECT CASE WHEN storage_format = 'parquet' THEN 'processed' ELSE 'original' END,
                   storage_key FROM dataset_versions
        """)
        for area, key in rows:
            parts = key.split("/")
            if len(parts) != 2 or not IDENTIFIER.fullmatch(parts[0]) or not FOLDERS["datasets", area].fullmatch(parts[1]):
                raise OSError("A dataset storage key is outside the reset scope.")

    def _scan(self, operation):
        manifest = []
        for folder, pattern in (FOLDERS | (FACTORY_FOLDERS if operation == "factory" else {})).items():
            base = self.root.joinpath(*folder)
            try:
                with _directory_chain(base) as descriptor, _entries(base, descriptor) as entries:
                    if folder[0] != "datasets":
                        self._collect(base, descriptor, folder, entries, pattern, manifest)
                        continue
                    for entry in entries:
                        if not IDENTIFIER.fullmatch(entry.name):
                            continue
                        child = base / entry.name
                        with _directory_chain(child) as nested, _entries(child, nested) as files:
                            self._collect(child, nested, (*folder, entry.name), files, pattern, manifest)
            except FileNotFoundError:
                # A missing optional directory is fine. A changing tree needs a fresh preflight.
                if os.path.lexists(base):
                    raise
        return manifest

    @staticmethod
    def _collect(path, descriptor, folder, entries, pattern, manifest):
        for entry in entries:
            if not pattern.fullmatch(entry.name):
                continue
            info = _metadata(path, descriptor, entry.name)
            if not _regular(info) or len(manifest) >= MAX_FILES:
                raise OSError("Unsafe managed reset manifest.")
            fingerprint = _fingerprint(info)
            manifest.append(((*folder, entry.name), list(fingerprint[:2] if folder == ("run",) else fingerprint)))

    def _delete(self, operation, parts, fingerprint):
        folders = FOLDERS | (FACTORY_FOLDERS if operation == "factory" else {})
        folder, name = tuple(parts[:-1]), parts[-1]
        if len(folder) == 3 and tuple(folder[:2]) in FOLDERS and folder[0] == "datasets":
            pattern = folders[folder[:2]] if IDENTIFIER.fullmatch(folder[2]) else None
        else:
            pattern = folders.get(folder) if not folder or folder[0] != "datasets" else None
        if pattern is None or not pattern.fullmatch(name):
            raise OSError("Invalid managed reset target.")
        path = self.root.joinpath(*folder)
        try:
            with _directory_chain(path) as descriptor:
                info = _metadata(path, descriptor, name)
                if folder == ("run",):
                    self._clear_live_log(path, descriptor, name, fingerprint, info)
                    return
                if not _regular(info) or list(_fingerprint(info)) != fingerprint:
                    raise OSError("Managed reset target changed.")
                if descriptor is None:
                    (path / name).unlink()
                else:
                    os.unlink(name, dir_fd=descriptor)
        except FileNotFoundError:
            # A journal replay can encounter files removed before interruption.
            return

    @staticmethod
    def _clear_live_log(path, descriptor, name, fingerprint, info):
        """Truncate launcher output through a validated handle while it is open."""
        if not _regular(info):
            raise OSError("Unsafe runtime log.")
        handle = _open_managed_file(path, descriptor, name)
        try:
            actual = os.fstat(handle)
            if not _regular(actual) or [actual.st_dev, actual.st_ino] != fingerprint:
                raise OSError("Runtime log changed.")
            os.ftruncate(handle, 0)
            os.fsync(handle)
        finally:
            os.close(handle)
