from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from io import BytesIO
import os
from pathlib import Path
from threading import Event
from uuid import UUID

from flask import Flask, Response
import pytest

from ai.connection import ConnectionManager
from ai.credentials import CredentialStore
from api.agent_jobs import AgentJobs
from api.report_settings import settings_api
from database import connection
from services.application_reset import ApplicationReset, own_storage, protect_requests
from services.application_settings import ApplicationSettings, PreferenceUpdate
from services.import_validation import ImportValidationError
from services.managed_storage import ManagedStorage
from test_dataset_storage import CSV, store


class SyntheticProtector:
    def protect(self, value):
        return b"synthetic:" + value[::-1]

    def unprotect(self, value):
        return value.removeprefix(b"synthetic:")[::-1]


@pytest.fixture
def workspace(store, tmp_path):
    root = tmp_path / "storage"
    credentials = CredentialStore(root / "credentials", protector=SyntheticProtector())
    manager = ConnectionManager(connect=store.connect, credentials=credentials)
    jobs = AgentJobs()
    reset = ApplicationReset(root, store.connect, manager, jobs, database_name="test.db")
    settings = ApplicationSettings(connect=store.connect)
    project = store.create_project("Synthetic project")
    imported = store.import_dataset(project["id"], BytesIO(CSV), "external.csv").dataset
    return root, store, manager, jobs, reset, settings, imported


def preview(reset, operation):
    return UUID(reset.preview(operation)["confirmation_id"])


def put(root, path, value=b"synthetic"):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(value)
    return target


def test_workspace_and_factory_boundaries_and_reimport(workspace, tmp_path):
    root, store, manager, jobs, reset, settings, imported = workspace
    original = next((root / "datasets" / "original").glob("*/source.csv"))
    frame = store.load_frame(imported["project_id"], imported["id"], imported["active_version_id"])
    store.save_version(imported["project_id"], imported["id"], imported["active_version_id"], frame)
    processed = next((root / "datasets" / "processed").glob("*/*.parquet"))
    external = put(tmp_path, "external.csv", CSV)
    bundled = put(tmp_path, "sample.csv", CSV)
    protected = put(root, "cache/disposable/private.tmp")
    scratch = put(root, "cache/disposable/scratch-" + "a" * 32 + ".tmp")
    logs = put(root, "logs/backend.log")
    run_log = put(root, "run/frontend.log")
    settings.update(PreferenceUpdate(report_export_format="json"))
    manager.configure_provider("openai", remember_openai=True)
    manager.set_credential("sk-synthetic-example", remember=True)
    assert manager.credential_status().mode == "protected"
    credential = root / "credentials" / "openai.dpapi"

    reset.execute("workspace", preview(reset, "workspace"))
    assert not any(path.exists() for path in (original, processed, scratch))
    assert settings.get().report_export_format == "json"
    assert manager.settings().provider == "openai" and credential.is_file()
    assert logs.read_bytes() == run_log.read_bytes() == b"synthetic"

    with run_log.open("ab") as live_log:
        reset.execute("factory", preview(reset, "factory"))
        live_log.flush()
    assert settings.get().report_export_format == "html"
    assert manager.settings().provider is None and not manager.credential_status().configured
    assert not credential.exists() and not logs.exists() and run_log.read_bytes() == b""
    assert external.read_bytes() == bundled.read_bytes() == CSV and protected.is_file()

    connection.initialize_database()
    reopened = ConnectionManager(connect=store.connect)
    assert reopened.settings().provider is None
    with closing(store.connect()) as db:
        assert db.execute("SELECT count(*) FROM projects").fetchone()[0] == 0
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    project = store.create_project("New project")
    new = store.import_dataset(project["id"], BytesIO(CSV), "external.csv").dataset
    result = store.load_frame(project["id"], new["id"], new["active_version_id"])
    assert result["quantity"].mean() == 2.5


def test_api_admission_and_confirmation(workspace):
    root, store, manager, jobs, reset, settings, _ = workspace
    app = Flask(__name__)
    app.register_blueprint(settings_api(settings, ManagedStorage(root=root), (), reset=reset))

    @app.get("/stream")
    def stream():
        return Response(iter([b"test"]), mimetype="text/event-stream")

    app.wsgi_app = protect_requests(app.wsgi_app, reset)
    client = app.test_client()
    base = "/api/v1/settings/reset"
    local = {"X-Local-Action": "1"}
    body = {"operation": "workspace"}
    assert client.post(base + "/preview", json=body).status_code == 403
    plan = client.post(base + "/preview", json=body, headers=local).json["data"]
    confirmed = {**body, "confirmation_id": plan["confirmation_id"], "phrase": "RESET"}
    assert client.post(base + "/execute", json={**confirmed, "phrase": "reset"}, headers=local).status_code == 422
    assert client.post(base + "/execute", json={**confirmed, "operation": "factory"}, headers=local).status_code == 422
    response = client.get("/stream", buffered=False)
    try:
        assert client.post(base + "/execute", json=confirmed, headers=local).status_code == 409
    finally:
        response.close()
    with jobs.reserve():
        assert client.post(base + "/execute", json=confirmed, headers=local).status_code == 409
    assert client.post(base + "/execute", json=confirmed, headers=local).status_code == 200
    assert client.post(base + "/execute", json=confirmed, headers=local).status_code == 422


def test_expired_and_concurrent_confirmation(workspace, monkeypatch):
    _, _, _, _, reset, _, _ = workspace
    tick = [0]
    reset.clock = lambda: tick[0]
    token = preview(reset, "workspace")
    tick[0] = 120
    with pytest.raises(ImportValidationError, match="expired"):
        reset.execute("workspace", token)
    token = preview(reset, "workspace")
    started, proceed = Event(), Event()
    run = reset._run

    def pause(operation):
        started.set()
        assert proceed.wait(5)
        return run(operation)

    monkeypatch.setattr(reset, "_run", pause)
    with ThreadPoolExecutor(max_workers=1) as executor:
        result = executor.submit(reset.execute, "workspace", token)
        try:
            assert started.wait(5)
            with pytest.raises(ImportValidationError, match="active"):
                reset.execute("workspace", token)
            with pytest.raises(ImportValidationError, match="in progress"):
                reset.admit()
        finally:
            proceed.set()
        assert result.result()["completed"]


def test_locked_file_failure_recovers_after_reopen(workspace, monkeypatch):
    root, store, manager, jobs, reset, _, _ = workspace
    original = next((root / "datasets" / "original").glob("*/source.csv"))
    scratch = put(root, "cache/disposable/scratch-" + "a" * 32 + ".tmp")
    unlink = Path.unlink if os.name == "nt" else os.unlink
    owner, method = (Path, "unlink") if os.name == "nt" else (os, "unlink")

    def locked(path, *args, **kwargs):
        if str(path).endswith(".tmp"):
            raise PermissionError()
        return unlink(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(owner, method, locked)
        with pytest.raises(ImportValidationError) as problem:
            reset.execute("workspace", preview(reset, "workspace"))
        assert problem.value.code == "RESET_INCOMPLETE"
    assert not original.exists() and scratch.exists()
    with closing(store.connect()) as db:
        assert db.execute("SELECT count(*) FROM datasets").fetchone()[0] == 1
    reopened = ApplicationReset(root, store.connect, manager, jobs, database_name="test.db")
    assert reopened.status()["pending"] == "workspace"
    with pytest.raises(ImportValidationError, match="in progress"):
        reopened.admit()
    reopened.recover()
    assert not scratch.exists() and reopened.status()["pending"] is None
    with closing(store.connect()) as db:
        assert db.execute("SELECT count(*) FROM datasets").fetchone()[0] == 0


def test_unsafe_hardlinks_and_journal_traversal(workspace, tmp_path):
    root, store, _, _, reset, _, _ = workspace
    external = put(tmp_path, "outside.txt")
    target = root / "cache" / "disposable" / ("scratch-" + "a" * 32 + ".tmp")
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(external, target)
    except PermissionError:
        pytest.skip("Hard-link creation blocked by the Windows restricted runner.")
    with pytest.raises(ImportValidationError) as problem:
        reset.execute("workspace", preview(reset, "workspace"))
    assert problem.value.code == "RESET_UNSAFE_STORAGE"
    assert external.read_bytes() == b"synthetic"


def test_reset_rejects_unsafe_database_key(workspace, tmp_path):
    root, store, _, _, reset, _, _ = workspace
    external = put(tmp_path, "outside.txt")
    with closing(store.connect()) as db, db:
        db.execute("UPDATE datasets SET source_key = '../../outside.txt'")
    with pytest.raises(OSError):
        reset._delete("factory", ["..", "outside.txt"], [])
    with pytest.raises(ImportValidationError) as problem:
        reset.execute("workspace", preview(reset, "workspace"))
    assert problem.value.code == "RESET_UNSAFE_STORAGE"
    assert external.read_bytes() == b"synthetic"
    assert list((root / "datasets" / "original").glob("*/source.csv"))
    assert reset.status()["pending"] is None


@pytest.mark.skipif(os.name != "nt", reason="Windows junction behavior")
def test_reset_rejects_windows_junction(workspace, tmp_path):
    import _winapi

    root, _, _, _, reset, _, _ = workspace
    outside = tmp_path / "unrelated"
    victim = put(outside, "scratch-" + "a" * 32 + ".tmp")
    cache = root / "cache" / "disposable"
    try:
        _winapi.CreateJunction(str(outside), str(cache))
    except PermissionError:
        pytest.skip("Junction creation blocked by the Windows restricted runner.")
    try:
        with pytest.raises(ImportValidationError) as problem:
            reset.execute("workspace", preview(reset, "workspace"))
        assert problem.value.code == "RESET_UNSAFE_STORAGE"
        assert victim.read_bytes() == b"synthetic"
    finally:
        cache.rmdir()


def test_storage_cannot_be_opened_by_a_second_api(workspace):
    root = workspace[0]
    with own_storage(root):
        with pytest.raises(OSError):
            own_storage(root)
    with own_storage(root):
        pass


@pytest.mark.skipif(os.name != "nt", reason="Windows mandatory deletion sharing")
def test_windows_open_file_blocks_reset_until_closed(workspace):
    root, _, _, _, reset, _, _ = workspace
    scratch = put(root, "cache/disposable/scratch-" + "b" * 32 + ".tmp")
    with scratch.open("rb"):
        with pytest.raises(ImportValidationError) as problem:
            reset.execute("workspace", preview(reset, "workspace"))
        assert problem.value.code == "RESET_INCOMPLETE"
    reset.recover()
    assert not scratch.exists()
