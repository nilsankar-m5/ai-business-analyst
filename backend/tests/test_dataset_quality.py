from contextlib import closing
from dataclasses import replace
from io import BytesIO
import hashlib
import json

import numpy as np
import pandas as pd
import pytest

import config
from database import connection
from services.data_cleaning import apply_cleaning, validate_operations
from services.data_quality import assess_data_quality
from services.dataset_profiling import profile_dataset
from services.dataset_quality import DatasetQuality
from services.dataset_storage import DatasetStorage
from services.import_validation import ImportLimits, ImportValidationError


def strict_json(result):
    return json.loads(json.dumps(result, allow_nan=False))


def test_profile_numerical_and_categorical_statistics():
    frame = pd.DataFrame({
        "Order ID": [10, 11, 12, 13, 14],
        "revenue": [1.0, 2.0, 3.0, np.inf, np.nan],
        "Status": ["Open", "Open", "Closed", "", None],
        "constant": [4, 4, 4, 4, 4],
        "country": ["UK", "UK", "IN", "IN", "IN"],
    })
    result = strict_json(profile_dataset(frame, dataset_id="dataset", version_id="version", top_values=1))
    assert (result["dataset_id"], result["version_id"]) == ("dataset", "version")
    assert result["row_count"] == result["column_count"] == 5
    assert result["missing_cells"] == 3
    assert result["missing_percentage"] == 12
    assert result["memory_bytes"] > 0
    assert result["columns"][0]["potential_identifier"]
    assert result["columns"][0]["numeric_statistics"] is None
    numbers = result["columns"][1]["numeric_statistics"]
    assert numbers == {
        "minimum": 1.0, "maximum": 3.0, "mean": 2.0, "median": 2.0,
        "standard_deviation": 1.0, "quartiles": {"q1": 1.5, "q2": 2.0, "q3": 2.5},
        "finite_count": 3,
    }
    assert result["columns"][2]["most_frequent_values"] == [{"value": "Open", "count": 2}]
    assert result["columns"][2]["cardinality"] == pytest.approx(2 / 3)
    assert result["columns"][3]["numeric_statistics"]["standard_deviation"] == 0.0
    assert result["columns"][4]["effective_role"] == "geography"


def test_dates_mixed_types_empty_and_nonfinite_profiles():
    frame = pd.DataFrame({
        "ship_date": ["2026-01-03", "invalid", "2026-01-01"],
        "mixed": pd.Series(["abc", 4, True], dtype=object),
        "blank": [None, None, None],
        "cost": [np.inf, -np.inf, np.nan],
        "observed": pd.to_datetime(["2026-01-03", "2026-01-02", None]),
    })
    result = strict_json(profile_dataset(frame))
    assert result["columns"][0]["date_range"] == {
        "minimum": "2026-01-01T00:00:00+00:00", "maximum": "2026-01-03T00:00:00+00:00"
    }
    assert result["columns"][1]["observed_types"] == {"text": 1, "number": 1, "boolean": 1}
    assert result["columns"][1]["logical_type"] == "mixed"
    assert result["columns"][2]["logical_type"] == "empty"
    assert result["columns"][3]["numeric_statistics"] is None
    assert result["columns"][4]["date_range"]["minimum"] == "2026-01-02T00:00:00+00:00"
    assert strict_json(profile_dataset(frame.iloc[:0]))["missing_percentage"] == 0
    assert strict_json(profile_dataset(pd.DataFrame()))["columns"] == []


def test_quality_flags_counts_and_classifies_outliers():
    frame = pd.DataFrame({
        "sku": ["a", "a", "b", "c", "d", "e", "f", "g"],
        "category": [" North", " North", "north", "NORTH ", "", "South", "West", "East"],
        "quantity": [1, 1, 2, 2, 3, 4, 100, np.inf],
        "ship_date": ["2026-01-01", "2026-01-01", "broken", None, None, None, None, None],
        "mixed": pd.Series([1, 1, "x", "x", None, None, None, None], dtype=object),
        "constant": ["local"] * 8,
    })
    result = strict_json(assess_data_quality(frame))
    issues = {(item["code"], tuple(item["columns"])): item for item in result["issues"]}
    assert issues["duplicate_rows", ()]["count"] == 1
    assert issues["duplicate_identifier", ("sku",)]["count"] == 1
    assert issues["surrounding_whitespace", ("category",)]["count"] == 3
    assert issues["inconsistent_capitalization", ("category",)]["count"] == 4
    assert issues["missing_values", ("category",)]["count"] == 1
    assert issues["invalid_numeric", ("quantity",)]["count"] == 1
    assert issues["invalid_date", ("ship_date",)]["count"] == 1
    assert issues["mixed_types", ("mixed",)]["classification"] == "potential"
    assert issues["constant_column", ("constant",)]["severity"] == "info"
    assert issues["potential_outlier", ("quantity",)]["count"] == 1
    assert issues["potential_outlier", ("quantity",)]["classification"] == "potential"


def run_ops(frame, operations, limits=None):
    return apply_cleaning(frame, validate_operations(operations), limits or ImportLimits())[0]


def test_cleaning_operations_preserve_input_and_apply_in_order():
    frame = pd.DataFrame({
        "name": [" north ", " north ", "SOUTH", None],
        "qty": pd.Series([1, 1, 2, pd.NA], dtype="Int64"),
        "date": ["2026-01-01", "2026-01-01", "2026-01-02", "2026-01-03"],
        "active": ["true", "true", "false", "0"],
        "drop": ["x", "x", "x", "x"],
    })
    original = frame.copy(deep=True)
    result = run_ops(frame, [
        {"kind": "drop_duplicates"},
        {"kind": "trim", "columns": ["name"]},
        {"kind": "change_case", "columns": ["name"], "case": "title"},
        {"kind": "fill_missing", "column": "name", "value": "Unknown"},
        {"kind": "replace", "column": "name", "old": "South", "new": "West"},
        {"kind": "convert", "column": "date", "dtype": "datetime"},
        {"kind": "convert", "column": "active", "dtype": "boolean"},
        {"kind": "drop_missing", "columns": ["qty"]},
        {"kind": "rename", "column": "qty", "new_name": "quantity"},
        {"kind": "drop_columns", "columns": ["drop"]},
    ])
    pd.testing.assert_frame_equal(frame, original)
    assert result.index.tolist() == [0, 2]
    assert result.columns.tolist() == ["name", "quantity", "date", "active"]
    assert result["name"].tolist() == ["North", "West"]
    assert result["active"].tolist() == [True, False]
    assert result["date"].iloc[-1].isoformat() == "2026-01-02T00:00:00+00:00"


@pytest.mark.parametrize(("method", "values", "expected"), [
    ("mean", [1.0, 2.0, pd.NA], 1.5),
    ("median", [1.0, 3.0, 20.0, pd.NA], 3.0),
    ("mode", ["a", "a", "b", None], "a"),
])
def test_imputation(method, values, expected):
    frame = pd.DataFrame({"value": pd.Series(values).convert_dtypes()})
    if method in {"mean", "median"}:
        frame["value"] = frame["value"].astype("Float64")
    result = run_ops(frame, [{"kind": "impute", "column": "value", "method": method}])
    assert result["value"].iloc[-1] == expected


def test_explicit_number_conversion_allows_fractional_imputation():
    frame = pd.DataFrame({"value": pd.Series([1, 2, pd.NA], dtype="Int64")})
    result = run_ops(frame, [{"kind": "convert", "column": "value", "dtype": "number"},
                             {"kind": "impute", "column": "value", "method": "mean"}])
    assert result["value"].tolist() == [1.0, 2.0, 1.5]


@pytest.mark.parametrize("operations", [
    [{"kind": "eval", "source": "ignored"}],
    [{"kind": "drop_duplicates", "unexpected": True}],
    [{"kind": "drop_missing", "columns": ["missing"]}],
    [{"kind": "drop_columns", "columns": ["first", "second"]}],
    [{"kind": "rename", "column": "first", "new_name": "second"}],
    [{"kind": "trim", "columns": ["second"]}],
    [{"kind": "fill_missing", "column": "second", "value": "wrong type"}],
    [{"kind": "fill_missing", "column": "second", "value": float("nan")}],
    [{"kind": "impute", "column": "first", "method": "mode"}],
    [{"kind": "convert", "column": "first", "dtype": "integer"}],
])
def test_cleaning_rejects_invalid_and_ambiguous_operations(operations):
    sample = pd.DataFrame({"first": ["one", "two", None], "second": [1, 2, None]})
    with pytest.raises(ImportValidationError) as error:
        run_ops(sample, operations)
    assert error.value.code == "INVALID_CLEANING"
    assert sample.iloc[0].tolist() == ["one", 1.0]


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    root = tmp_path / "storage"
    for name in ("DATABASE_DIR", "ORIGINAL_DATA_DIR", "PROCESSED_DATA_DIR",
                 "REPORTS_DIR", "CACHE_DIR", "LOGS_DIR"):
        monkeypatch.setattr(config, name, root / getattr(config, name).relative_to(config.STORAGE_DIR))
    monkeypatch.setattr(connection, "DATABASE_PATH", config.DATABASE_DIR / "m74.db")
    connection.initialize_database()
    store = DatasetStorage(root=root / "datasets")
    return store, DatasetQuality(store), store.create_project("Service operations")["id"]


def import_fixture(store, project):
    data = b"work_id,region,quantity\nA, North ,2\nA, North ,2\nB,SOUTH,\nC,south,10\n"
    dataset = store.import_dataset(project, BytesIO(data), "work-orders.csv").dataset
    return data, dataset["id"], dataset["active_version_id"]


def test_end_to_end_profile_quality_cleaning_round_trip(workspace):
    store, service, project = workspace
    data, dataset, source = import_fixture(store, project)
    before = service.profile(project, dataset)
    assert (before["row_count"], before["missing_cells"], before["duplicate_rows"]) == (4, 1, 1)
    issues = service.assess(project, dataset)["issues"]
    assert {"missing_values", "duplicate_rows", "duplicate_identifier",
            "surrounding_whitespace", "inconsistent_capitalization"}.issubset(
                {item["code"] for item in issues}
            )
    service.correct_role(project, dataset, source, "quantity", "identifier")
    corrected = service.profile(project, dataset)["columns"][2]
    assert corrected["suggested_role"] == "quantity"
    assert corrected["effective_role"] == "identifier"
    assert corrected["numeric_statistics"] is None
    service.correct_role(project, dataset, source, "quantity", None)
    operations = [{"kind": "drop_duplicates"}, {"kind": "trim", "columns": ["region"]},
                  {"kind": "change_case", "columns": ["region"], "case": "title"},
                  {"kind": "impute", "column": "quantity", "method": "mean"}]
    preview = strict_json(service.preview(project, dataset, operations, sample_size=2))
    assert preview["before"] == {"rows": 4, "columns": 3, "missing_cells": 1, "duplicate_rows": 1}
    assert preview["after"] == {"rows": 3, "columns": 3, "missing_cells": 0, "duplicate_rows": 0}
    assert preview["affected_row_count"] == 4
    assert len(preview["affected_records"]) == 2
    assert preview["affected_records"][1]["after"] is None
    assert len(store.list_versions(project, dataset)) == 1
    confirmed = service.confirm(project, dataset, operations, preview["preview_token"],
                                confirmed=True, activate=True)
    assert confirmed["parent_version_id"] == source and confirmed["version_number"] == 2
    assert json.loads(confirmed["transformation_json"])[-1]["method"] == "mean"
    assert store.get_dataset(project, dataset)["active_version_id"] == confirmed["id"]
    fresh = DatasetQuality(DatasetStorage(root=store.root)).profile(project, dataset)
    assert (fresh["row_count"], fresh["missing_cells"], fresh["duplicate_rows"]) == (3, 0, 0)
    assert fresh["columns"][2]["numeric_statistics"]["mean"] == 6.0
    assert store.load_frame(project, dataset)["region"].tolist() == ["North", "South", "South"]
    assert store.load_frame(project, dataset, source)["region"].tolist() == [" North ", " North ", "SOUTH", "south"]
    with store.open_source(project, dataset) as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == hashlib.sha256(data).hexdigest()


def test_stale_tampered_cross_project_expired_and_replayed_previews(workspace, monkeypatch):
    store, service, project = workspace
    _, dataset, source = import_fixture(store, project)
    ops = [{"kind": "trim", "columns": ["region"]}]
    token = service.preview(project, dataset, ops)["preview_token"]
    other = store.create_project("Other")["id"]
    for selected_project, changes, ticket in (
        (project, [{"kind": "drop_duplicates"}], token),
        (other, ops, token),
        (project, ops, token + "a"),
        (project, ops, token + "é"),
    ):
        with pytest.raises(ImportValidationError) as failure:
            service.confirm(selected_project, dataset, changes, ticket, confirmed=True)
        assert failure.value.code == "STALE_CLEANING_PREVIEW"
    with pytest.raises(ImportValidationError, match="confirmation"):
        service.confirm(project, dataset, ops, token, confirmed=False)
    with monkeypatch.context() as patch:
        from services import dataset_quality
        patch.setattr(dataset_quality.time, "time", lambda: 9_999_999_999)
        with pytest.raises(ImportValidationError) as failure:
            service.confirm(project, dataset, ops, token, confirmed=True)
        assert failure.value.code == "STALE_CLEANING_PREVIEW"
    version = service.confirm(project, dataset, ops, token, confirmed=True)
    assert store.get_dataset(project, dataset)["active_version_id"] == source
    with pytest.raises(ImportValidationError) as failure:
        service.confirm(project, dataset, ops, token, confirmed=True)
    assert failure.value.code == "PREVIEW_ALREADY_CONFIRMED"
    next_preview = service.preview(project, dataset, ops)
    store.set_active_version(project, dataset, version["id"])
    with pytest.raises(ImportValidationError) as failure:
        service.confirm(project, dataset, ops, next_preview["preview_token"], confirmed=True)
    assert failure.value.code == "STALE_CLEANING_PREVIEW"
    assert len(store.list_versions(project, dataset)) == 2


def test_prediction_caps_and_failed_publication_leave_source_intact(workspace, monkeypatch):
    store, service, project = workspace
    _, dataset, source = import_fixture(store, project)
    with pytest.raises(ImportValidationError):
        service.profile(project, dataset, top_values=11)
    with pytest.raises(ImportValidationError):
        service.preview(project, dataset, [{"kind": "trim", "columns": ["region"]}], sample_size=11)
    with pytest.raises(ImportValidationError) as failure:
        profile_dataset(pd.DataFrame({"value": [1, 2]}), limits=replace(ImportLimits(), max_rows=1))
    assert failure.value.code == "RESOURCE_LIMIT"
    ops = [{"kind": "trim", "columns": ["region"]}]
    token = service.preview(project, dataset, ops)["preview_token"]

    def fail(*_args):
        raise OSError("injected publication failure")

    with monkeypatch.context() as patch:
        patch.setattr(store, "_publish", fail)
        with pytest.raises(OSError, match="injected"):
            service.confirm(project, dataset, ops, token, confirmed=True, activate=True)
    assert store.get_dataset(project, dataset)["active_version_id"] == source
    assert len(store.list_versions(project, dataset)) == 1
    assert not list((store.root / "processed").rglob("*.parquet"))
    with closing(store.connect()) as db:
        assert not db.execute("SELECT 1 FROM dataset_versions WHERE confirmation_id IS NOT NULL").fetchone()
    assert store.verify_source(project, dataset)
    assert service.confirm(project, dataset, ops, token, confirmed=True)["version_number"] == 2


def test_guard_rechecks_active_version_in_storage_transaction(workspace, monkeypatch):
    store, service, project = workspace
    _, dataset, source = import_fixture(store, project)
    alternate = store.save_version(project, dataset, source, store.load_frame(project, dataset))
    ops = [{"kind": "trim", "columns": ["region"]}]
    token = service.preview(project, dataset, ops)["preview_token"]
    save = store.save_version

    def change_active_then_save(*args, **kwargs):
        store.set_active_version(project, dataset, alternate["id"])
        return save(*args, **kwargs)

    monkeypatch.setattr(store, "save_version", change_active_then_save)
    with pytest.raises(ImportValidationError) as failure:
        service.confirm(project, dataset, ops, token, confirmed=True, activate=True)
    assert failure.value.code == "STALE_CLEANING_PREVIEW"
    assert len(store.list_versions(project, dataset)) == 2


def test_large_text_replacements_and_lossy_number_conversion_are_rejected():
    frame = pd.DataFrame({"category": ["a"] * 12})
    tight = replace(ImportLimits(), max_memory_bytes=3000)
    with pytest.raises(ImportValidationError) as failure:
        run_ops(frame, [{"kind": "replace", "column": "category", "old": "a", "new": "z" * 1024}], tight)
    assert failure.value.code == "RESOURCE_LIMIT"
    with pytest.raises(ImportValidationError, match="precision"):
        run_ops(pd.DataFrame({"value": ["9007199254740993", "2.5"]}),
                [{"kind": "convert", "column": "value", "dtype": "number"}])
