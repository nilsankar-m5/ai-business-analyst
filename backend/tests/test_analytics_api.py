from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event
import hashlib
import importlib.util
import sqlite3

import pytest

from api import analytics
from test_dataset_api import BASE, WRITE, app_module, client, create, problem, result, upload


ANALYTICS = BASE + "/analytics"
CSV = (b"date,region,revenue,cogs,units\n2026-01-01,East,10,5,1\n2026-01-02,East,20,10,2\n"
       b"2026-01-31,West,30,15,3\n2026-02-01,West,40,20,4\n2026-02-02,West,200,100,20\n")


@pytest.fixture
def scope(client):
    project = create(client)
    dataset = result(upload(client, project, CSV), 201)["dataset"]
    return {"project_id": project, "dataset_id": dataset["id"], "version_id": dataset["active_version_id"]}


def execute(client, scope, operation="statistics", **parameters):
    return client.post(ANALYTICS + "/execute", json={**scope, "operation": operation, **parameters}, headers=WRITE)


def detail(client, scope, result_id, part=""):
    return client.get(f"{ANALYTICS}/results/{result_id}{part}", query_string={"project_id": scope["project_id"]})


def test_discovery_and_local_write_screening(client, scope):
    caps = result(client.get(ANALYTICS + "/capabilities"))
    assert {item["id"] for item in caps["operations"]} == {
        "statistics", "kpi", "trend", "period_comparison", "correlation", "group_comparison", "outliers", "chart",
    }
    assert caps["chart_sources"]["heatmap"] == "correlation"
    assert caps["limits"]["correlation_columns"] == 12
    definitions = result(client.get(ANALYTICS + "/kpis"))
    assert len(definitions) == 24 and all("calculate" not in item for item in definitions)
    gross = next(item for item in definitions if item["identifier"] == "gross_profit_margin")
    assert gross["required_roles"] == ["revenue", "cogs"]
    assert gross["dimensional_roles"] == ["cogs", "revenue"]
    for headers in ({}, {**WRITE, "Origin": "https://example.test"}):
        problem(client.post(ANALYTICS + "/execute", headers=headers, json={**scope, "operation": "statistics"}),
                403, "FORBIDDEN_ORIGIN")


def test_validation_limits_and_failed_runs_are_not_persisted(client, scope, monkeypatch):
    for case in ({"operation": "unsupported"}, {"operation": "correlation", "columns": ["revenue"]},
                 {"operation": "statistics", "extra": True}, {"operation": "statistics", "version_id": None}):
        problem(client.post(ANALYTICS + "/execute", json={**scope, **case}, headers=WRITE),
                422, "INVALID_ANALYTICAL_REQUEST")
    problem(execute(client, scope, columns=["unknown"]), 422, "INVALID_ANALYTICAL_COLUMN")
    problem(execute(client, scope, filters=[{"column": "revenue", "operator": "gt", "value": "20"}]),
            422, "INVALID_ANALYTICAL_FILTER")
    problem(execute(client, scope, "trend", grain="day", date_column="date",
                    period={"start": "2020-01-01", "end": "2026-01-01"},
                    metric={"kind": "aggregate", "aggregation": "count"}), 422, "ANALYTICAL_PERIOD_LIMIT")
    problem(client.post(ANALYTICS + "/execute", data=" " * 128_001, content_type="application/json", headers=WRITE),
            413, "ANALYTICAL_REQUEST_LIMIT")
    monkeypatch.setattr(analytics, "MAX_RESULT_BYTES", 32)
    problem(execute(client, scope, columns=["revenue"]), 413, "ANALYTICAL_RESULT_LIMIT")
    assert result(client.get(ANALYTICS + "/results", query_string=scope))["total"] == 0


def test_chart_evidence_pagination_and_scope(app_module, client, scope):
    request = {
        **scope, "operation": "trend", "date_column": "date", "grain": "month",
        "metric": {"kind": "aggregate", "aggregation": "sum", "column": "revenue", "unit": "USD"},
    }
    successful = result(client.post(ANALYTICS + "/execute", json=request, headers=WRITE), 201)
    chart = result(execute(client, scope, "chart", chart_type="line", title="Revenue", source=request), 201)
    chart_id = chart["result"]["id"]
    assert result(detail(client, scope, chart_id)) == chart
    assert result(detail(client, scope, chart_id, "/evidence"))["id"] == chart["result"]["evidence"]["id"]
    assert [row["value"] for row in result(detail(client, scope, chart_id, "/chart"))["specification"]["data"]] == [60, 240]
    problem(detail(client, scope, successful["result"]["id"], "/chart"), 404, "NOT_FOUND")
    problem(detail(client, scope, "not-a-uuid"), 422, "INVALID_ANALYTICAL_REQUEST")
    page = result(client.get(ANALYTICS + "/results", query_string={**scope, "page_size": 1}))
    assert page["total"] == 2 and page["items"][0]["id"] == chart_id
    page2 = result(client.get(ANALYTICS + "/results", query_string={**scope, "page_size": 1, "page": 2}))
    assert page2["items"][0]["id"] == successful["result"]["id"]
    assert result(client.get(ANALYTICS + "/results", query_string={**scope, "operation": "trend"}))["total"] == 1
    assert result(client.get(ANALYTICS + "/results", query_string={"project_id": scope["project_id"], "version_id": scope["version_id"]}))["total"] == 2
    other = create(client, "Other")
    problem(detail(client, {"project_id": other}, chart_id), 404, "NOT_FOUND")
    problem(execute(client, {**scope, "project_id": other}), 404, "NOT_FOUND")
    other_dataset = result(upload(client, scope["project_id"], CSV + b"2026-03-01,East,50,25,5\n"), 201)["dataset"]
    mixed_scope = {**scope, "dataset_id": other_dataset["id"]}
    problem(execute(client, mixed_scope), 404, "NOT_FOUND")
    problem(client.get(ANALYTICS + "/results", query_string=mixed_scope), 404, "NOT_FOUND")
    for part in ("", "/evidence", "/chart"):
        path = f"{ANALYTICS}/results/{chart_id}{part}"
        assert client.get(path, query_string=scope).status_code == 200
        problem(client.get(path, query_string=mixed_scope), 404, "NOT_FOUND")
        problem(client.get(path, query_string={**scope, "version_id": other_dataset["active_version_id"]}),
                404, "NOT_FOUND")
    with closing(app_module.storage.connect()) as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            db.execute("UPDATE analytical_results SET version_sha256 = ? WHERE id = ?", ("0" * 64, chart_id))
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            db.execute("UPDATE analytical_results SET project_id = ? WHERE id = ?", (other, chart_id))


def test_restart_historical_snapshot_unavailable_and_source_integrity(app_module, client, scope):
    successful = result(execute(client, scope, columns=["revenue"]), 201)
    unavailable = result(execute(client, scope, "kpi", kpi="net_profit", grain="additive_records"), 201)
    calc = unavailable["result"]["evidence"]["calculation"]
    assert calc["status"] == "unavailable" and calc["values"]["value"] is None
    assert calc["warnings"][0]["code"] == "MISSING_ROLE"
    project, dataset, version = (scope[name] for name in ("project_id", "dataset_id", "version_id"))
    operations = [{"kind": "drop_columns", "columns": ["cogs"]}]
    preview = app_module.quality.preview(project, dataset, operations, version)
    child = app_module.quality.confirm(project, dataset, operations, preview["preview_token"], confirmed=True, activate=True)
    wrong = {**scope, "version_id": child["id"]}
    problem(execute(client, wrong, columns=["cogs"]), 422, "INVALID_ANALYTICAL_COLUMN")
    assert result(execute(client, wrong, columns=["revenue"]), 201)["version_number"] == 2

    app_module.app.extensions["storage_ownership"].close()
    spec = importlib.util.find_spec("app")
    restarted = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(restarted)
    reopened = restarted.app.test_client()
    result_id = successful["result"]["id"]
    assert result(detail(reopened, scope, result_id)) == successful
    assert result(detail(reopened, scope, unavailable["result"]["id"])) == unavailable
    assert result(client.get(ANALYTICS + "/results", query_string=scope))["total"] == 2
    assert successful["result"]["evidence"]["calculation"]["version_sha256"] == hashlib.sha256(CSV).hexdigest()
    with restarted.storage.open_source(project, dataset) as stream:
        assert stream.read() == CSV
    assert restarted.storage.verify_source(project, dataset)


def test_integrity_failure_is_sanitized(app_module, client, scope):
    project, dataset = scope["project_id"], scope["dataset_id"]
    record = app_module.storage.get_dataset(project, dataset)
    path = app_module.storage.root / "original" / record["source_key"]
    path.write_bytes(b"synthetic corruption")
    issue = problem(execute(client, scope), 409, "INTEGRITY_MISMATCH")
    assert "path" not in str(issue).lower()
    assert result(client.get(ANALYTICS + "/results", query_string=scope))["total"] == 0


def test_execution_admission_and_transaction_rollback(app_module, client, scope, monkeypatch):
    entered, resume = Event(), Event()
    calculate = analytics.AnalyticalEngine.execute

    def held(engine, request):
        entered.set()
        assert resume.wait(5)
        return calculate(engine, request)

    with monkeypatch.context() as patch, ThreadPoolExecutor(max_workers=1) as executor:
        patch.setattr(analytics.AnalyticalEngine, "execute", held)
        first = executor.submit(execute, app_module.app.test_client(), scope)
        try:
            assert entered.wait(5)
            problem(execute(client, scope), 429, "ANALYTICS_BUSY")
        finally:
            resume.set()
        result(first.result(timeout=10), 201)

    insert = analytics.analytical_results.insert

    def fail_after_insert(*args):
        insert(*args)
        raise sqlite3.OperationalError("synthetic private diagnostic")

    monkeypatch.setattr(analytics.analytical_results, "insert", fail_after_insert)
    failure = problem(execute(client, scope), 500, "PROCESSING_FAILED")
    assert "synthetic private diagnostic" not in str(failure)
    assert result(client.get(ANALYTICS + "/results", query_string=scope))["total"] == 1
