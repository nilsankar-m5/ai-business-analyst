"""REST report lifecycle and preferences with isolated storage."""

from hashlib import sha256
from io import BytesIO
import os
from uuid import uuid4

from flask import Flask

from api.datasets import dataset_api
from api.report_settings import reports_api, settings_api
from services.application_settings import ApplicationSettings
from services.dataset_quality import DatasetQuality
from services.executive_reports import ExecutiveReports
from services.managed_storage import ManagedStorage
from test_business_intelligence import fixture
from test_executive_reports import save_statistics
from test_tool_executor import SOURCE, workspace


LOCAL = {"Origin": "http://localhost:3000", "X-Local-Action": "1"}


def client_for(storage, settings, tmp_path):
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(reports_api(ExecutiveReports(storage, settings=settings), (LOCAL["Origin"],)))
    app.register_blueprint(settings_api(settings, ManagedStorage(root=tmp_path, database_name="tools.db"), (LOCAL["Origin"],)))
    app.register_blueprint(dataset_api(storage, DatasetQuality(storage), (LOCAL["Origin"],)))
    return app.test_client()


def test_report_rest_snapshot_ownership_and_exports(workspace, tmp_path):
    storage, _, scope = fixture(workspace)
    source = save_statistics(storage, scope)
    settings = ApplicationSettings(connect=storage.connect)
    client = client_for(storage, settings, tmp_path)
    endpoint, query = "/api/v1/reports", scope.model_dump()
    request = {"title": "<script>Example</script>", "objective": "Private test objective",
               "sources": [source.model_dump(mode="json")]}
    assert client.get(endpoint + "/capabilities").json["data"]["sections"]
    assert client.post(endpoint, query_string=query, json=request).status_code == 403
    assert client.post(endpoint, query_string=query, json={**request, "version_id": scope.version_id}, headers=LOCAL).status_code == 422
    created = client.post(endpoint, query_string=query, json=request, headers=LOCAL)
    assert created.status_code == 201
    snapshot = created.json["data"]
    url = f'{endpoint}/{snapshot["id"]}'
    assert client.get(endpoint, query_string=query).json["data"]["items"][0]["id"] == snapshot["id"]
    assert client.get(url, query_string=query).json["data"] == snapshot
    evidence = snapshot["evidence"][0]["reference"]["evidence_id"]
    assert client.get(f"{url}/evidence/{evidence}", query_string=query).json["data"]["reference"]["evidence_id"] == evidence
    assert client.get(f"{url}/evidence/{uuid4()}", query_string=query).status_code == 404
    other = {**query, "project_id": storage.create_project("Other project")["id"]}
    for part in ("", f"/evidence/{evidence}", "/export"):
        assert client.get(url + part, query_string=other).status_code == 404
    assert client.delete(url, query_string=other, json={"confirmed": True}, headers=LOCAL).status_code == 404
    for format_, mime in (("html", "text/html"), ("markdown", "text/markdown"), ("json", "application/json")):
        exported = client.get(f"{url}/export", query_string={**query, "format": format_})
        assert exported.status_code == 200 and exported.mimetype == mime
        assert exported.headers["Content-Disposition"].startswith("attachment;")
        assert exported.headers["Cache-Control"] == "no-store"
        assert b"<script>Example</script>" not in exported.data or format_ == "json"
    assert client.get(url + "/export", query_string={**query, "format": "../x"}).status_code == 422
    assert client.patch("/api/v1/settings/preferences", json={"report_export_format": "json",
                        "include_objective_in_exports": False}, headers=LOCAL).status_code == 200
    exported = client.get(url + "/export", query_string=query)
    assert exported.mimetype == "application/json" and "objective" not in exported.json
    assert client.get(url, query_string=query).json["data"] == snapshot
    for confirmation in (False, 1, "true"):
        assert client.delete(url, query_string=query, json={"confirmed": confirmation}, headers=LOCAL).status_code == 422
    assert client.delete(url, query_string=query, json={"confirmed": True}, headers=LOCAL).status_code == 200
    assert client.get(url, query_string=query).status_code == 404
    with storage.open_source(scope.project_id, scope.dataset_id) as stream:
        assert sha256(stream.read()).hexdigest() == sha256(SOURCE).hexdigest() == snapshot["version_sha256"]


def test_settings_rest_persistence_and_cache_boundary(workspace, tmp_path):
    storage, _, scope = fixture(workspace)
    settings = ApplicationSettings(connect=storage.connect, upload_ceiling=1000)
    storage.settings = settings
    client = client_for(storage, settings, tmp_path)
    base = "/api/v1/settings"
    url = base + "/preferences"
    assert client.get(url).json["data"]["preferences"]["report_export_format"] == "html"
    assert client.patch(url, json={"api_key": "synthetic-key"}, headers=LOCAL).status_code == 422
    invalid = client.patch(url, json={"max_upload_bytes": "private-value"}, headers=LOCAL)
    assert invalid.status_code == 422 and b"private-value" not in invalid.data
    assert client.get(base + "/storage", headers={"Origin": "https://example.invalid"}).status_code == 403
    assert client.patch(url, json={"max_upload_bytes": 1000}, headers=LOCAL).status_code == 422
    changes = {"report_export_format": "markdown", "group_report_numbers": True, "max_upload_bytes": 12}
    assert client.patch(url, json=changes, headers=LOCAL).status_code == 200
    reopened = ApplicationSettings(connect=storage.connect, upload_ceiling=1000)
    assert reopened.get().model_dump() == {**changes, "include_objective_in_exports": True}
    uploaded = client.post("/api/v1/datasets/import", headers=LOCAL,
                           data={"project_id": scope.project_id, "file": (BytesIO(SOURCE), "large.csv")})
    assert uploaded.status_code == 413
    cache = tmp_path / "cache" / "disposable"
    cache.mkdir()
    scratch = cache / ("scratch-" + "f" * 32 + ".tmp")
    scratch.write_bytes(b"disposable")
    os.utime(scratch, (1_600_000_000, 1_600_000_000))
    protected = cache / "protected.txt"
    protected.write_bytes(b"protected")
    assert client.get(base + "/storage").json["data"]["areas"]["cache"]["files"] == 2
    preview = client.post(base + "/storage/cache/preview", json={}, headers=LOCAL).json["data"]
    cleanup = base + "/storage/cache/cleanup"
    assert preview["files"] == 1
    assert client.post(cleanup, json={"confirmation_id": str(uuid4()), "confirmed": True}, headers=LOCAL).status_code == 422
    assert client.post(cleanup, json={"confirmation_id": preview["confirmation_id"], "confirmed": False}, headers=LOCAL).status_code == 422
    assert scratch.exists()
    deleted = client.post(cleanup, json={"confirmation_id": preview["confirmation_id"], "confirmed": True}, headers=LOCAL)
    assert deleted.json["data"]["deleted_files"] == 1 and not scratch.exists()
    assert protected.read_bytes() == b"protected"
    assert client.get(base + "/privacy").json["data"]["google_oauth"] == "deferred"
    from config import APP_IDENTITY, APP_VERSION

    about = client.get(base + "/about").json["data"]
    assert {key: about[key] for key in APP_IDENTITY} == APP_IDENTITY
    assert about["version"] == APP_VERSION
