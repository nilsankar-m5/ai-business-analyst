from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import hashlib
import importlib
import threading

from openpyxl import Workbook
import pytest

import config
from database import connection


CSV = b"work_id,region,quantity\nA, North ,2\nA, North ,2\nB,SOUTH,\nC,south,10\nD,East,4\nE,East,5\n"
WRITE = {"X-Local-Action": "1", "Origin": "http://127.0.0.1:3000"}
BASE = "/api/v1"


@pytest.fixture
def app_module(tmp_path, monkeypatch):
    root = tmp_path / "runtime"
    for key in ("DATABASE_DIR", "ORIGINAL_DATA_DIR", "PROCESSED_DATA_DIR", "REPORTS_DIR", "CACHE_DIR", "LOGS_DIR"):
        monkeypatch.setattr(config, key, root / getattr(config, key).relative_to(config.STORAGE_DIR))
    monkeypatch.setattr(connection, "DATABASE_PATH", config.DATABASE_DIR / "api.db")
    monkeypatch.setenv("DATASET_MAX_FILE_BYTES", "8192")
    spec = importlib.util.find_spec("app")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def client(app_module):
    return app_module.app.test_client()


def result(response, status=200):
    assert response.status_code == status, response.get_json()
    payload = response.get_json()
    assert payload["success"] is True and payload["error"] is None
    return payload["data"]


def problem(response, status, code):
    assert response.status_code == status, response.get_json()
    payload = response.get_json()
    assert payload["success"] is False and payload["data"] is None
    assert payload["error"]["code"] == code
    return payload["error"]


def create(client, name="Service operations"):
    return result(client.post(BASE + "/projects", json={"name": name}, headers=WRITE), 201)["id"]


def upload(client, project, content=CSV, filename="records.csv", **fields):
    return client.post(BASE + "/datasets/import",
                       data={"project_id": project, "file": (BytesIO(content), filename), **fields},
                       headers=WRITE)


def stored(client, project):
    return result(upload(client, project), 201)["dataset"]


def test_project_management_home_security_and_validation(client):
    assert result(client.get(BASE + "/home/summary"))["project_count"] == 0
    for headers in ({}, {**WRITE, "Origin": "https://untrusted.example"}, {**WRITE, "Origin": "null"}):
        problem(client.post(BASE + "/projects", json={"name": "Refuse"}, headers=headers), 403, "FORBIDDEN_ORIGIN")
    problem(client.post(BASE + "/projects", json={"name": " "}, headers=WRITE), 422, "INVALID_REQUEST")
    project = create(client)
    assert result(client.get(BASE + "/projects"))["items"][0]["id"] == project
    assert result(client.get(BASE + f"/projects/{project}"))["name"] == "Service operations"
    assert result(client.get(BASE + f"/projects/{project}/summary"))["dataset_count"] == 0
    assert result(client.get(BASE + "/home/summary"))["recent_projects"][0]["id"] == project
    problem(client.get(BASE + "/projects/missing"), 404, "NOT_FOUND")
    problem(client.get(BASE + "/projects?page=0"), 422, "INVALID_REQUEST")
    assert client.get(BASE + "/projects", headers={"Host": "untrusted.example"}).status_code == 400


def test_csv_import_paging_filters_profile_and_role(client):
    project = create(client)
    dataset = stored(client, project)
    base = BASE + f'/datasets/{dataset["id"]}'
    scope = {"project_id": project}
    assert "source_key" not in dataset
    assert result(client.get(BASE + "/home/summary"))["dataset_count"] == 1
    assert result(client.get(BASE + "/datasets", query_string=scope))["total"] == 1
    assert result(client.get(base, query_string=scope))["original_filename"] == "records.csv"
    active = result(client.get(base + "/active-version", query_string=scope))
    assert active["row_count"] == 6 and active["column_count"] == 3
    assert result(client.get(base + "/versions", query_string=scope)) == [active]
    assert result(client.get(base + "/versions/" + active["id"], query_string=scope)) == active
    records = result(client.get(base + "/preview", query_string={**scope, "page": 2, "page_size": 2}))
    assert records["total"] == 6 and [row[0] for row in records["rows"]] == ["B", "C"]
    records = result(client.get(base + "/preview", query_string={
        **scope, "search": "east", "filter_column": "region", "filter_value": "EAST",
        "sort_column": "quantity", "sort_direction": "desc",
    }))
    assert records["rows"] == [["E", "East", 5], ["D", "East", 4]]
    assert result(client.get(base + "/preview", query_string={
        **scope, "filter_column": "quantity", "filter_value": "",
    }))["rows"] == [["B", "SOUTH", None]]
    problem(client.get(base + "/preview", query_string={**scope, "sort_column": "invalid"}), 422, "INVALID_COLUMN")
    assert result(client.get(base + "/profile", query_string=scope))["missing_cells"] == 1
    assert result(client.get(base + "/profile/columns/2", query_string=scope))["column"]["suggested_role"] == "quantity"
    result(client.patch(base + "/columns/role", json={**scope, "version_id": active["id"],
                                                     "column": "quantity", "role": "identifier"}, headers=WRITE))
    assert result(client.get(base + "/columns", query_string=scope))[2]["semantic_role"] == "identifier"
    issues = result(client.get(base + "/quality", query_string=scope))["issues"]
    assert {item["code"]: item["count"] for item in issues}["duplicate_rows"] == 1
    other = create(client, "Other project")
    problem(client.get(base, query_string={"project_id": other}), 404, "NOT_FOUND")


def test_duplicate_and_encoding_fallback(client):
    project = create(client)
    first = stored(client, project)
    conflict = problem(upload(client, project), 409, "DUPLICATE_SOURCE")
    assert conflict["details"]["matches"][0]["same_parse"] is True
    second = result(upload(client, project, allow_duplicate="true"), 201)["dataset"]
    assert second["id"] != first["id"]
    content = "nom;ville\nAndré;Paris\n".encode("cp1252")
    problem(upload(client, project, content, "encoded.csv"), 422, "ENCODING_REQUIRED")
    result(upload(client, project, content, "encoded.csv", delimiter=";", encoding="cp1252"), 201)


def workbook():
    out = BytesIO()
    book = Workbook()
    for label, value in [("Orders", 10), ("Returns", 2)]:
        sheet = book.active if label == "Orders" else book.create_sheet()
        sheet.title = label
        sheet.append(["item", "qty"])
        sheet.append(["bolt", value])
    book.save(out)
    book.close()
    return out.getvalue()


def test_worksheet_selection_and_temporary_cleanup(client, app_module):
    project = create(client)
    data = workbook()
    sheets = result(client.post(BASE + "/datasets/import/worksheets",
                                data={"file": (BytesIO(data), "example.xlsx")}, headers=WRITE))
    assert sheets["worksheets"] == ["Orders", "Returns"]
    assert not list((app_module.storage.root / "original").iterdir())
    assert problem(upload(client, project, data, "example.xlsx"), 422, "WORKSHEET_REQUIRED")["details"]["worksheets"] == sheets["worksheets"]
    assert not list((app_module.storage.root / "original").iterdir())
    dataset = result(upload(client, project, data, "example.xlsx", worksheet="Returns"), 201)["dataset"]
    assert dataset["worksheet"] == "Returns"
    assert app_module.storage.load_frame(project, dataset["id"]).iloc[0].tolist() == ["bolt", 2]


def test_limits_and_invalid_files(client):
    project = create(client)
    options = result(client.get(BASE + "/datasets/import/options"))
    maximum = options["max_file_bytes"]
    data = b"a,b\n1," + b"x" * (maximum - 7) + b"\n"
    assert len(data) == maximum
    result(upload(client, project, data), 201)
    details = problem(upload(client, project, data + b"x"), 413, "FILE_TOO_LARGE")["details"]
    assert details["maximum_size_bytes"] == maximum and details["actual_size_bytes"] == maximum + 1
    details = problem(upload(client, project, b"x" * options["max_request_bytes"]), 413, "FILE_TOO_LARGE")["details"]
    assert details["actual_size_bytes"] is None
    problem(upload(client, project, b""), 422, "EMPTY_FILE")
    problem(upload(client, project, b"bad", "bad.xlsx"), 422, "INVALID_XLSX")
    problem(upload(client, project, b"a,b\n1,2\n", "bad.txt"), 415, "UNSUPPORTED_FORMAT")


def test_cleaning_preview_confirmation_replay_and_original(client, app_module):
    project = create(client)
    dataset = stored(client, project)
    base = BASE + f'/datasets/{dataset["id"]}'
    scope = {"project_id": project}
    ops = [{"kind": "drop_duplicates"}]
    assert result(client.get(BASE + "/datasets/clean/options"))["preview_ttl_seconds"] == 900
    preview = result(client.post(base + "/clean", headers=WRITE,
                                 json={**scope, "mode": "preview", "operations": ops}))
    assert preview["before"]["rows"] == 6 and preview["after"]["rows"] == 5
    request = {**scope, "mode": "confirm", "operations": ops, "confirmed": True,
               "preview_token": preview["preview_token"]}
    problem(client.post(base + "/clean", headers=WRITE,
                        json={**request, "operations": [{"kind": "trim", "columns": ["region"]}]}), 409, "STALE_CLEANING_PREVIEW")
    # Independent clients emulate concurrent requests using the same service instance.
    barrier = threading.Barrier(2)
    def confirm():
        with app_module.app.test_client() as other:
            barrier.wait(timeout=5)
            return other.post(base + "/clean", headers=WRITE, json=request)
    with ThreadPoolExecutor(max_workers=2) as workers:
        responses = [future.result(timeout=15) for future in [workers.submit(confirm), workers.submit(confirm)]]
    assert sorted(response.status_code for response in responses) == [201, 409]
    derived = result(next(response for response in responses if response.status_code == 201), 201)
    problem(next(response for response in responses if response.status_code == 409), 409, "PREVIEW_ALREADY_CONFIRMED")
    assert result(client.get(base + "/active-version", query_string=scope))["id"] == dataset["active_version_id"]
    result(client.patch(base + "/active-version", headers=WRITE, json={**scope, "version_id": derived["id"]}))
    assert result(client.get(base + "/profile", query_string=scope))["duplicate_rows"] == 0
    original = result(client.get(base + "/profile", query_string={**scope, "version_id": dataset["active_version_id"]}))
    assert original["duplicate_rows"] == 1
    assert result(client.get(base + "/integrity", query_string=scope)) == {
        "verified": True, "sha256": hashlib.sha256(CSV).hexdigest(),
    }
    assert len(result(client.get(base + "/versions", query_string=scope))) == 2


def test_expired_preview_and_invalid_cleaning_are_structured(client, monkeypatch):
    from services import dataset_quality
    project = create(client)
    dataset = stored(client, project)
    base = BASE + f'/datasets/{dataset["id"]}/clean'
    scope = {"project_id": project}
    problem(client.post(base, headers=WRITE, json={**scope, "mode": "preview", "operations": [{"kind": "unsupported"}]}),
            422, "INVALID_REQUEST")
    operations = [{"kind": "drop_duplicates"}]
    preview = result(client.post(base, headers=WRITE, json={**scope, "mode": "preview", "operations": operations}))
    monkeypatch.setattr(dataset_quality.time, "time", lambda: 9_999_999_999)
    problem(client.post(base, headers=WRITE, json={**scope, "mode": "confirm", "operations": operations,
                                                 "confirmed": True, "preview_token": preview["preview_token"]}),
            409, "STALE_CLEANING_PREVIEW")
