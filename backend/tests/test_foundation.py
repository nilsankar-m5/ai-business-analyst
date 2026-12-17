import importlib
import sqlite3
from contextlib import closing

import pytest

import config
from database import connection


@pytest.fixture
def storage(tmp_path, monkeypatch):
    paths = {
        "DATABASE_DIR": "database",
        "ORIGINAL_DATA_DIR": "datasets/original",
        "PROCESSED_DATA_DIR": "datasets/processed",
        "REPORTS_DIR": "reports",
        "CACHE_DIR": "cache",
        "LOGS_DIR": "logs",
    }
    for name, path in paths.items():
        monkeypatch.setattr(config, name, tmp_path / path)
    monkeypatch.setattr(connection, "DATABASE_PATH", tmp_path / "database/test.db")
    return tmp_path, paths


@pytest.fixture
def app_module(storage):
    # Run startup against the temporary database, without caching the app module.
    spec = importlib.util.find_spec("app")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_storage_initialization(storage):
    root, paths = storage
    config.initialize_storage()
    config.initialize_storage()
    assert all((root / path).is_dir() for path in paths.values())


def test_database_connection_and_foreign_keys(app_module):
    with closing(connection.get_connection()) as db:
        assert db.execute("SELECT 1 AS value").fetchone()["value"] == 1
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        db.execute("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
        db.execute("CREATE TABLE child (parent_id INTEGER REFERENCES parent(id))")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO child VALUES (1)")


def test_health_success(app_module):
    response = app_module.app.test_client().get("/api/v1/health")
    assert response.status_code == 200
    assert response.get_json() == {
        "success": True,
        "data": {
            "application": "AI Business Analyst",
            "version": config.APP_VERSION,
            "backend": "online",
            "database": "connected",
        },
        "error": None,
    }


def test_health_database_unavailable(app_module, monkeypatch, caplog):
    def unavailable():
        raise sqlite3.OperationalError("private diagnostic details")

    monkeypatch.setattr(app_module, "get_connection", unavailable)
    response = app_module.app.test_client().get("/api/v1/health")
    assert response.status_code == 503
    assert "Database health check failed (OperationalError)" in caplog.text
    assert "private diagnostic details" not in caplog.text
    assert all(record.exc_info is None for record in caplog.records)
    assert response.get_json() == {
        "success": False,
        "data": None,
        "error": {
            "code": "DATABASE_UNAVAILABLE",
            "message": "Database connection failed",
        },
    }


@pytest.mark.parametrize(
    "origin, allowed",
    [
        ("http://localhost:3000", True),
        ("http://127.0.0.1:3000", True),
        ("http://localhost:3001", False),
        ("https://example.test", False),
    ],
)
def test_health_cors(app_module, origin, allowed):
    client = app_module.app.test_client()
    for method in ("GET", "OPTIONS"):
        response = client.open(
            "/api/v1/health",
            method=method,
            headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
        )
        assert response.headers.get("Access-Control-Allow-Origin") == (
            origin if allowed else None
        )
