from contextlib import closing
from dataclasses import replace
from io import BytesIO
import hashlib
import sqlite3
from zipfile import ZIP_DEFLATED, ZipFile

from openpyxl import Workbook
import pandas as pd
import pytest

import config
from database import connection
from database.migrations import write_transaction
from database.repositories import dataset_columns, projects
from services.dataset_storage import DatasetStorage
from services.import_validation import ImportLimits, ImportValidationError


CSV = b"item,quantity\nbolt,2\nnut,3\n"


@pytest.fixture
def store(tmp_path, monkeypatch):
    root = tmp_path / "storage"
    for name in ("DATABASE_DIR", "ORIGINAL_DATA_DIR", "PROCESSED_DATA_DIR",
                 "REPORTS_DIR", "CACHE_DIR", "LOGS_DIR"):
        monkeypatch.setattr(config, name, root / getattr(config, name).relative_to(config.STORAGE_DIR))
    monkeypatch.setattr(connection, "DATABASE_PATH", config.DATABASE_DIR / "test.db")
    connection.initialize_database()
    return DatasetStorage(root=root / "datasets")


@pytest.fixture
def project(store):
    return store.create_project("Test workspace")["id"]


def workbook_bytes(*, multiple=False, distant=False):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Orders"
    sheet.append(["item", "quantity"])
    sheet.append(["bolt", 2])
    if distant:
        sheet["Z2"] = 3
    if multiple:
        other = workbook.create_sheet("Returns")
        other.append(["item", "quantity"])
        other.append(["nut", 3])
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def test_initial_and_repeated_migrations_preserve_records(store, project):
    connection.initialize_database()
    with closing(connection.get_connection()) as database:
        names = {row[0] for row in database.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
        assert names == {"schema_migrations", "projects", "datasets",
                         "dataset_versions", "dataset_columns", "analytical_results", "ai_connection_preferences",
                         "conversations", "conversation_messages", "conversation_summaries", "agent_executions",
                         "continuation_checkpoints", "business_intelligence_results", "executive_reports",
                         "application_preferences", "pending_application_reset", "application_reset_revision"}
        assert database.execute("SELECT version FROM schema_migrations").fetchall()[0][0] == 1
        assert [row[0] for row in database.execute("SELECT version FROM schema_migrations ORDER BY version")] == [1, 2, 3, 4, 5, 6, 7, 8, 9]
        assert projects.get(database, project)["name"] == "Test workspace"
        assert database.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert database.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_csv_registration_preserves_source_and_reopens(store, project, tmp_path):
    original = tmp_path / "engineer-example.csv"
    original.write_bytes(CSV)
    with original.open("rb") as stream:
        dataset = store.import_dataset(project, stream, original.name).dataset
    assert original.read_bytes() == CSV
    expected = hashlib.sha256(CSV).hexdigest()
    assert dataset["source_sha256"] == expected
    assert dataset["source_size"] == len(CSV)
    assert dataset["original_filename"] == original.name
    assert dataset["source_key"] == f'{dataset["id"]}/source.csv'
    assert (store.root / "original" / dataset["source_key"]).read_bytes() == CSV
    version_id = dataset["active_version_id"]
    with closing(connection.get_connection()) as db:
        columns = dataset_columns.list_for_version(db, project, dataset["id"], version_id)
    assert [(row["position"], row["name"]) for row in columns] == [(0, "item"), (1, "quantity")]
    assert columns[1]["inferred_type"] == "Int64"
    reopened = DatasetStorage(root=store.root)
    assert reopened.get_version(project, dataset["id"], version_id)["row_count"] == 2
    assert reopened.list_datasets(project) == [dataset]
    assert reopened.verify_source(project, dataset["id"])
    assert reopened.load_frame(project, dataset["id"])["quantity"].tolist() == [2, 3]
    assert reopened.list_datasets(store.create_project("Other")["id"]) == []


def test_workbook_discovery_and_sheet_specific_duplicate(store, project):
    content = workbook_bytes(multiple=True)
    assert store.inspect_workbook(BytesIO(content), "service.xlsx") == ["Orders", "Returns"]
    with pytest.raises(ImportValidationError) as rejected:
        store.import_dataset(project, BytesIO(content), "service.xlsx")
    assert rejected.value.code == "WORKSHEET_REQUIRED"
    assert rejected.value.details["worksheets"] == ["Orders", "Returns"]
    first = store.import_dataset(project, BytesIO(content), "service.xlsx",
                                 options={"worksheet": "Orders"}).dataset
    duplicate = store.import_dataset(project, BytesIO(content), "service.xlsx",
                                     options={"worksheet": "Returns"})
    assert duplicate.dataset is None and duplicate.duplicates[0]["same_parse"] is False
    second = store.import_dataset(project, BytesIO(content), "service.xlsx",
                                  options={"worksheet": "Returns"}, allow_duplicate=True).dataset
    assert first["id"] != second["id"]
    assert first["source_sha256"] == second["source_sha256"]
    assert store.load_frame(project, second["id"]).iloc[0].tolist() == ["nut", 3]


def test_csv_duplicate_and_different_parser_settings(store, project):
    first = store.import_dataset(project, BytesIO(CSV), "first.csv").dataset
    match = store.import_dataset(project, BytesIO(CSV), "second.csv")
    assert match.dataset is None
    assert match.duplicates[0]["id"] == first["id"]
    assert match.duplicates[0]["same_parse"] is True
    other = store.import_dataset(project, BytesIO(CSV), "second.csv", options={"encoding": "utf-8"})
    assert other.dataset is None and other.duplicates[0]["same_parse"] is False
    assert len(list((store.root / "original").iterdir())) == 1


def test_csv_explicit_encoding_fallback(store, project):
    content = "nom;ville\nAndré;Paris\n".encode("cp1252")
    with pytest.raises(ImportValidationError, match="encoding"):
        store.import_dataset(project, BytesIO(content), "sample.csv")
    dataset = store.import_dataset(project, BytesIO(content), "sample.csv",
                                   options={"encoding": "cp1252", "delimiter": ";"}).dataset
    assert store.load_frame(project, dataset["id"]).iloc[0].tolist() == ["André", "Paris"]


@pytest.mark.parametrize(("filename", "content", "code"), [
    ("empty.csv", b"", "EMPTY_FILE"),
    ("headers.csv", b"item,quantity\n", "EMPTY_DATASET"),
    ("malformed.csv", b"a,b\n1,2,3\n", "INVALID_ROW"),
    ("quoted.csv", b'a,b\n"unfinished,2', "INVALID_CSV"),
    ("binary.csv", b"a,b\n\x00,2", "INVALID_CSV"),
    ("duplicate.csv", b"a,a\n1,2\n", "INVALID_HEADER"),
    ("broken.xlsx", b"not a workbook", "INVALID_XLSX"),
    ("other.xls", b"content", "UNSUPPORTED_FORMAT"),
    ("../escaped.csv", CSV, "UNSAFE_FILENAME"),
    ("C:\\private.csv", CSV, "UNSAFE_FILENAME"),
    ("NUL.csv", CSV, "UNSAFE_FILENAME"),
    ("name:stream.csv", CSV, "UNSAFE_FILENAME"),
    ("reparse\\example.csv", CSV, "UNSAFE_FILENAME"),
])
def test_invalid_uploads_leave_no_registration(store, project, filename, content, code):
    with pytest.raises(ImportValidationError) as rejected:
        store.import_dataset(project, BytesIO(content), filename)
    assert rejected.value.code == code
    assert not store.list_datasets(project)
    assert not list((store.root / "original").rglob("*"))


def test_file_size_contract_accepts_exact_limit(store, project):
    store.limits = replace(store.limits, max_file_bytes=len(CSV))
    assert store.limits.max_request_bytes > len(CSV)
    assert store.import_dataset(project, BytesIO(CSV), "exact.csv").dataset
    for known in (None, len(CSV) + 1):
        with pytest.raises(ImportValidationError) as rejected:
            store.import_dataset(project, BytesIO(CSV + b"x"), "oversize.csv", known_size=known)
        assert rejected.value.status == 413
        assert rejected.value.response()["error"]["details"]["actual_size_bytes"] == known
        assert rejected.value.details["maximum_size_bytes"] == len(CSV)


@pytest.mark.parametrize(("setting", "limit", "filename", "contents"), [
    ("max_rows", 1, "data.csv", lambda: CSV),
    ("max_columns", 1, "data.csv", lambda: CSV),
    ("max_memory_bytes", 64, "data.csv", lambda: CSV),
    ("max_archive_bytes", 256, "data.xlsx", workbook_bytes),
    ("max_archive_members", 1, "data.xlsx", workbook_bytes),
    ("max_columns", 2, "data.xlsx", lambda: workbook_bytes(distant=True)),
])
def test_resource_limits(store, project, setting, limit, filename, contents):
    store.limits = replace(store.limits, **{setting: limit})
    with pytest.raises(ImportValidationError) as rejected:
        store.import_dataset(project, BytesIO(contents()), filename)
    assert rejected.value.code == "RESOURCE_LIMIT"


def test_archive_path_traversal_rejected(store, project):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("../workbook.xml", "<workbook/>")
    stream.seek(0)
    with pytest.raises(ImportValidationError) as rejected:
        store.import_dataset(project, stream, "suspect.xlsx")
    assert rejected.value.code == "UNSAFE_XLSX"


def test_version_isolation_and_parquet_round_trip(store, project):
    dataset = store.import_dataset(project, BytesIO(CSV), "data.csv").dataset
    dataset_id = dataset["id"]
    original = dataset["active_version_id"]
    working = store.load_frame(project, dataset_id)
    working.loc[0, "quantity"] = 9
    processed = store.save_version(project, dataset_id, original, working)
    assert processed["parent_version_id"] == original
    assert processed["version_number"] == 2
    assert (store.root / "processed" / processed["storage_key"]).is_file()
    pd.testing.assert_frame_equal(store.load_frame(project, dataset_id, processed["id"]), working)
    assert store.load_frame(project, dataset_id)["quantity"].tolist() == [2, 3]
    store.set_active_version(project, dataset_id, processed["id"])
    assert store.load_frame(project, dataset_id)["quantity"].tolist() == [9, 3]
    with store.open_source(project, dataset_id) as source:
        assert not source.writable() and source.read() == CSV
    assert [row["id"] for row in store.list_versions(project, dataset_id)] == [original, processed["id"]]


def test_cross_dataset_version_references_rejected(store, project):
    one = store.import_dataset(project, BytesIO(CSV), "one.csv").dataset
    two = store.import_dataset(project, BytesIO(CSV), "two.csv", allow_duplicate=True).dataset
    with pytest.raises(ImportValidationError):
        store.set_active_version(project, one["id"], two["active_version_id"])
    with pytest.raises(ImportValidationError):
        store.save_version(project, one["id"], two["active_version_id"],
                           store.load_frame(project, one["id"]))
    with closing(connection.get_connection()) as db:
        with pytest.raises(sqlite3.IntegrityError), write_transaction(db):
            db.execute("UPDATE datasets SET active_version_id = ? WHERE id = ?",
                       (two["active_version_id"], one["id"]))
        with pytest.raises(sqlite3.IntegrityError), write_transaction(db):
            db.execute("""
                INSERT INTO dataset_versions
                (id,dataset_id,version_number,parent_version_id,storage_format,storage_key,
                 sha256,size_bytes,row_count,column_count)
                VALUES ('wrong', ?, 2, ?, 'parquet', 'invalid', ?, 1, 1, 1)
            """, (one["id"], two["active_version_id"], "a" * 64))


def test_publish_failure_rolls_back_and_removes_stage(store, project, monkeypatch):
    def fail(_stage, _target):
        raise OSError("publication failed")

    monkeypatch.setattr(store, "_publish", fail)
    with pytest.raises(OSError, match="publication failed"):
        store.import_dataset(project, BytesIO(CSV), "test.csv")
    assert not store.list_datasets(project)
    assert not list((store.root / "original").rglob("*"))


def test_integrity_detection_and_safe_orphan_recovery(store, project):
    record = store.import_dataset(project, BytesIO(CSV), "data.csv").dataset
    protected = store.root / "original" / record["source_key"]
    orphan = store.root / "original" / ("a" * 32) / "source.csv"
    orphan.parent.mkdir()
    orphan.write_bytes(b"unpublished")
    (orphan.parent / ".source.csv.pending").write_bytes(b"stage")
    notes = orphan.parent / "notes.txt"
    notes.write_text("leave unrelated files", encoding="utf-8")
    assert store.recover_unpublished() == 2
    assert protected.read_bytes() == CSV and notes.exists()
    protected.write_bytes(b"simulated external modification")
    assert not store.verify_source(project, record["id"])
    with pytest.raises(ImportValidationError) as error:
        store.load_frame(project, record["id"])
    assert error.value.code == "INTEGRITY_MISMATCH"
    with pytest.raises(ImportValidationError):
        store._artifact("original", "../source.csv")


@pytest.mark.parametrize(("suffix", "content"), [("csv", CSV), ("xlsx", workbook_bytes())])
def test_source_parser_uses_the_verified_stream(store, project, monkeypatch, tmp_path, suffix, content):
    dataset = store.import_dataset(project, BytesIO(content), f"source.{suffix}").dataset
    original = store._artifact("original", dataset["source_key"])
    substituted = tmp_path / f"replacement.{suffix}"
    substituted.write_bytes(b"unverified replacement")
    paths = iter([original, substituted])
    monkeypatch.setattr(store, "_artifact", lambda *_: next(paths))
    assert store.load_frame(project, dataset["id"]).iloc[0].tolist() == ["bolt", 2]
    assert next(paths) == substituted
    assert original.read_bytes() == content


def test_startup_recovery_only_removes_abandoned_staging(store, project):
    record = store.import_dataset(project, BytesIO(CSV), "data.csv").dataset
    original = store.root / "original" / record["source_key"]
    version = store.save_version(project, record["id"], record["active_version_id"],
                                 store.load_frame(project, record["id"]), activate=True)
    current = store.root / "processed" / version["storage_key"]
    abandoned = current.with_name(f".{'f' * 32}.parquet.pending")
    unregistered_final = current.with_name(f"{'e' * 32}.parquet")
    unrelated = current.with_name(".notes.pending")
    for path in (abandoned, unregistered_final, unrelated):
        path.write_bytes(b"synthetic")
    version_bytes = current.read_bytes()
    assert store.recover_unpublished(staging_only=True) == 1
    assert store.recover_unpublished(staging_only=True) == 0
    assert not abandoned.exists()
    assert original.read_bytes() == CSV
    assert current.read_bytes() == version_bytes
    assert unregistered_final.exists() and unrelated.exists()


def test_old_database_data_survives_migration(store, tmp_path, monkeypatch):
    previous_database = tmp_path / "previous.db"
    with closing(sqlite3.connect(previous_database)) as db, db:
        db.execute("CREATE TABLE engineer_data (value TEXT NOT NULL)")
        db.execute("INSERT INTO engineer_data VALUES ('preserved')")
    monkeypatch.setattr(connection, "DATABASE_PATH", previous_database)
    connection.initialize_database()
    with closing(connection.get_connection()) as db:
        assert db.execute("SELECT value FROM engineer_data").fetchone()[0] == "preserved"
        assert db.execute("SELECT version FROM schema_migrations").fetchone()[0] == 1


def test_csv_large_integers_and_leading_zero_identifiers(store, project):
    sample = b"id,value,label\n0001,9007199254740993,a\n0002,,b\n"
    dataset = store.import_dataset(project, BytesIO(sample), "precision.csv").dataset
    frame = store.load_frame(project, dataset["id"])
    assert frame["id"].tolist() == ["0001", "0002"]
    assert frame["value"].iloc[0] == 9007199254740993
    assert pd.isna(frame["value"].iloc[1])


def test_formula_without_cached_value_is_not_executed(store, project):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["value", "formula"])
    sheet.append([2, "=1+1"])
    stream = BytesIO()
    workbook.save(stream)
    workbook.close()
    stream.seek(0)
    dataset = store.import_dataset(project, stream, "formula.xlsx").dataset
    frame = store.load_frame(project, dataset["id"])
    assert frame["value"].iloc[0] == 2
    assert pd.isna(frame["formula"].iloc[0])


def test_xml_entity_declaration_rejected(store, project):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("xl/workbook.xml", '<!DOCTYPE workbook [<!ENTITY x "test">]><workbook/>')
    stream.seek(0)
    with pytest.raises(ImportValidationError) as rejected:
        store.import_dataset(project, stream, "entity.xlsx")
    assert rejected.value.code == "UNSAFE_XLSX"


def test_failure_after_publication_removes_unregistered_source(store, project, monkeypatch):
    from database.repositories import datasets

    def fail(*_args):
        raise OSError("failure after publication")

    monkeypatch.setattr(datasets, "get", fail)
    with pytest.raises(OSError, match="failure after publication"):
        store.import_dataset(project, BytesIO(CSV), "test.csv")
    assert not store.list_datasets(project)
    assert not list((store.root / "original").rglob("*"))
