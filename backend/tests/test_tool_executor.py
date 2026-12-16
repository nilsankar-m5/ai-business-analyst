from contextlib import closing
import hashlib
from io import BytesIO
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest

import config
from ai.agent import tool_executor
from ai.agent.contracts import ExecutionContext, ToolCallRequest, ToolExecutionResult
from ai.agent.tool_executor import ToolExecutor
from ai.agent.tool_registry import ANALYTICAL_TOOLS, ToolRegistry
from analytics.contracts import KPIRequest, StatisticsRequest
from analytics.engine import AnalyticalEngine
from database import connection
from database.repositories import analytical_results
from services.dataset_storage import DatasetStorage
from services.import_validation import ImportValidationError


SOURCE = (
    b"date,region,revenue,cogs,quantity,currency\n2026-01-01,East,100,40,2,USD\n"
    b"2026-01-02,West,300,180,4,USD\n2026-02-01,East,0,0,0,USD\n2026-02-02,West,200,80,6,USD\n"
)
METRIC = {"kind": "aggregate", "aggregation": "sum", "column": "revenue", "unit": "USD"}
KPI = {
    "kpi": "gross_profit_margin", "grain": "additive_records",
    "mappings": {"revenue": "revenue", "cogs": "cogs"}, "units": {"revenue": "USD", "cogs": "USD"},
}
TREND = {"date_column": "date", "grain": "month", "metric": METRIC}


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    for name in ("DATABASE_DIR", "ORIGINAL_DATA_DIR", "PROCESSED_DATA_DIR", "REPORTS_DIR", "CACHE_DIR", "LOGS_DIR"):
        monkeypatch.setattr(config, name, tmp_path / getattr(config, name).relative_to(config.STORAGE_DIR))
    monkeypatch.setattr(connection, "DATABASE_PATH", config.DATABASE_DIR / "tools.db")
    connection.initialize_database()
    storage = DatasetStorage(root=tmp_path / "datasets")
    project_id = storage.create_project("Synthetic sales")["id"]
    dataset = storage.import_dataset(project_id, BytesIO(SOURCE), "synthetic.csv").dataset
    context = ExecutionContext(request_id=uuid4(), project_id=project_id, dataset_id=dataset["id"],
                               version_id=dataset["active_version_id"], provider="ollama", model="synthetic")
    return storage, context, ToolExecutor(storage)


def run(executor, context, name, arguments=None):
    call = ToolCallRequest(call_id=uuid4(), name=name, arguments=arguments or {})
    result = executor.execute(context, call)
    assert result.call_id == call.call_id
    assert ToolExecutionResult.model_validate_json(result.model_dump_json()) == result
    return result


def test_registry_inventory_and_provider_schemas():
    tools = ANALYTICAL_TOOLS.tools()
    assert {item.name for item in tools} == {
        "profile_dataset", "assess_data_quality", "descriptive_statistics", "business_kpi", "historical_trend",
        "period_comparison", "correlation", "group_comparison", "outlier_detection", "chart_data",
    }
    assert ANALYTICAL_TOOLS.get("delete_dataset") is None
    with pytest.raises(ValueError, match="unique"):
        ToolRegistry((tools[0], tools[0]))
    for tool, definition in zip(tools, ANALYTICAL_TOOLS.provider_definitions(), strict=True):
        schema = definition.parameters
        assert tool.result is ToolExecutionResult and definition.read_only is True
        assert schema["type"] == "object" and schema["additionalProperties"] is False
        assert set(schema.get("required", ())) == set(tool.required_inputs)
        assert all(key not in json.dumps(schema) for key in ("project_id", "dataset_id", "version_id"))
    chart = ANALYTICAL_TOOLS.get("chart_data")
    assert chart.required_inputs == ("chart_type", "title")
    assert chart.provider_definition().parameters["$defs"]["TrendChartSource"]["additionalProperties"] is False


@pytest.mark.parametrize(("name", "args", "code"), [
    ("delete_dataset", {}, "unknown_tool"),
    ("descriptive_statistics", {"project_id": "1" * 32}, "invalid_tool_arguments"),
    ("descriptive_statistics", {"version_id": None}, "invalid_tool_arguments"),
    ("descriptive_statistics", {"operation": "quality"}, "invalid_tool_arguments"),
    ("descriptive_statistics", {"frequency_limit": 101}, "invalid_tool_arguments"),
    ("profile_dataset", {"top_values": 11}, "invalid_tool_arguments"),
    ("business_kpi", {"grain": "additive_records", "kpi": "unsupported"}, "invalid_tool_arguments"),
    ("correlation", {"columns": ["revenue"]}, "invalid_tool_arguments"),
    ("chart_data", {"chart_type": "line", "title": "test", "source": {
        "operation": "trend", **TREND, "dataset_id": "2" * 32,
    }}, "invalid_tool_arguments"),
    ("chart_data", {"chart_type": "line", "title": "test", "source": {
        "operation": "statistics", "columns": ["revenue"],
    }}, "invalid_tool_arguments"),
    ("chart_data", {"chart_type": "line", "title": "test", "columns": ["revenue"]}, "invalid_tool_arguments"),
    ("historical_trend", {**TREND, "grain": "day", "period": {
        "start": "2020-01-01", "end": "2026-12-31",
    }}, "tool_limit_reached"),
])
def test_invalid_arguments_and_limits(workspace, name, args, code):
    storage, context, executor = workspace
    result = run(executor, context, name, args)
    assert result.status == "failed" and result.error.code == code
    assert result.evidence == ()
    with closing(storage.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM analytical_results").fetchone()[0] == 0


@pytest.mark.parametrize(("name", "args", "key", "expected"), [
    ("profile_dataset", {"top_values": 2}, "row_count", 4),
    ("assess_data_quality", {}, "row_count", 4),
    ("descriptive_statistics", {"columns": ["revenue"]}, "row_count", 4),
    ("business_kpi", KPI, "value", 50.0),
    ("historical_trend", TREND, "direction", "falling"),
    ("period_comparison", {"date_column": "date", "mode": "month_over_month", "metric": METRIC,
                           "comparison": {"start": "2026-02-01", "end": "2026-03-01"}}, "absolute_difference", -200),
    ("correlation", {"columns": ["revenue", "quantity"]}, "columns", ["revenue", "quantity"]),
    ("group_comparison", {"groups": [{"column": "region"}], "metric": METRIC}, "contribution_denominator", 600),
    ("outlier_detection", {"column": "revenue"}, "potential_outlier_count", 0),
    ("chart_data", {"chart_type": "line", "title": "Revenue by month",
                    "source": {"operation": "trend", **TREND}}, "chart", None),
])
def test_all_registered_tools_return_retrievable_evidence(workspace, name, args, key, expected):
    _, context, executor = workspace
    result = run(executor, context, name, args)
    assert result.status == "completed" and result.data["limitation"] is None
    reference, = result.evidence
    snapshot = executor.get_evidence(context, reference)
    assert snapshot is not None and snapshot.evidence.id == reference.evidence_id
    calc = snapshot.evidence.calculation
    assert calc.model_dump(mode="json") == result.data["calculation"]
    assert reference.version_sha256 == hashlib.sha256(SOURCE).hexdigest()
    if name == "chart_data":
        assert [point["value"] for point in calc.values[key]["data"]] == [400, 200]
        assert snapshot.chart_reference.evidence_ids == [reference.evidence_id]
    else:
        assert calc.values[key] == expected
    if name == "correlation":
        assert calc.values["matrix"][0][1] == pytest.approx(0.8)


def test_synthetic_workflow_matches_engine_without_mutating_source(workspace):
    storage, context, executor = workspace
    scope = context.model_dump(include={"project_id", "dataset_id", "version_id"})
    engine = AnalyticalEngine(storage)
    filt = {"column": "region", "operator": "equals", "value": "East"}
    for tool, args, request in (
        ("descriptive_statistics", {"columns": ["revenue"], "filters": [filt]},
         StatisticsRequest(**scope, columns=["revenue"], filters=[filt])),
        ("business_kpi", {**KPI, "filters": [filt]}, KPIRequest(**scope, **KPI, filters=[filt])),
    ):
        outcome = run(executor, context, tool, args)
        direct = engine.execute(request)
        assert outcome.data["calculation"] == direct.evidence.calculation.model_dump(mode="json")
        assert outcome.data["calculation"]["selected_rows"] == 2
        if tool == "descriptive_statistics":
            assert outcome.data["calculation"]["values"]["columns"]["revenue"]["mean"] == 50
        else:
            assert outcome.data["denominator"] == 100
            assert outcome.data["calculation"]["units"]["result"] == "%"
            assert outcome.data["calculation"]["values"]["value"] == 60
    assert storage.verify_source(context.project_id, context.dataset_id)
    with storage.open_source(context.project_id, context.dataset_id) as stream:
        assert stream.read() == SOURCE
    assert len(storage.list_versions(context.project_id, context.dataset_id)) == 1


def test_chart_scope_binds_filters_once_and_zero_is_available(workspace):
    _, context, executor = workspace
    filters = [{"column": "quantity", "operator": "equals", "value": 0}]
    chart = run(executor, context, "chart_data", {"chart_type": "line", "title": "Zero activity", "filters": filters,
                                                "source": {"operation": "trend", **TREND}})
    assert chart.data["calculation"]["values"]["chart"]["data"][0]["value"] == 0
    missing = run(executor, context, "business_kpi", {"kpi": "gross_profit_margin", "grain": "additive_records"})
    assert missing.status == "completed" and missing.data["status"] == "unavailable"
    assert missing.data["calculation"]["values"]["value"] is None and missing.evidence


def test_pinned_historical_version_and_project_isolation(workspace):
    storage, context, executor = workspace
    project, dataset, version = context.project_id, context.dataset_id, context.version_id
    historical = run(executor, context, "descriptive_statistics", {"columns": ["revenue"]})
    derived_frame = storage.load_frame(project, dataset, version).iloc[:2].copy()
    derived = storage.save_version(project, dataset, version, derived_frame)
    storage.set_active_version(project, dataset, derived["id"])
    assert run(executor, context, "descriptive_statistics", {"columns": ["revenue"]}).data["calculation"]["input_rows"] == 4
    newer = context.model_copy(update={"version_id": derived["id"]})
    assert run(executor, newer, "descriptive_statistics", {"columns": ["revenue"]}).data["calculation"]["input_rows"] == 2
    assert executor.get_evidence(newer, historical.evidence[0]) is None
    foreign_project = storage.create_project("Separate synthetic project")["id"]
    foreign = context.model_copy(update={"project_id": foreign_project})
    assert run(executor, foreign, "profile_dataset").error.code == "tool_scope_unavailable"
    foreign_dataset = storage.import_dataset(foreign_project, BytesIO(SOURCE), "foreign.csv").dataset
    mismatched = context.model_copy(update={"version_id": foreign_dataset["active_version_id"]})
    assert run(executor, mismatched, "descriptive_statistics").error.code == "tool_scope_unavailable"
    assert executor.get_evidence(foreign, historical.evidence[0]) is None
    forged = historical.evidence[0].model_copy(update={"version_sha256": "f" * 64})
    assert executor.get_evidence(context, forged) is None
    assert storage.get_dataset(project, dataset)["active_version_id"] == derived["id"]


def test_bounded_inline_summary_preserves_full_evidence(workspace):
    storage, context, executor = workspace
    columns = ",".join(f"value_{i}" for i in range(100))
    rows = ",".join("1" for _ in range(100)) + "\n" + ",".join("2" for _ in range(100))
    wide = storage.import_dataset(context.project_id, BytesIO(f"{columns}\n{rows}\n".encode()), "wide.csv").dataset
    selected = context.model_copy(update={"dataset_id": wide["id"], "version_id": wide["active_version_id"]})
    result = run(executor, selected, "descriptive_statistics")
    assert result.data["limitation"] == "inline_result_limit" and result.data["calculation"] is None
    assert len(result.model_dump_json().encode()) < tool_executor.MAX_INLINE_BYTES
    assert executor.get_evidence(selected, result.evidence[0]).evidence.calculation.values["summarized_column_count"] == 100


def test_snapshot_limit_and_sanitized_failures(workspace, monkeypatch):
    storage, context, executor = workspace
    monkeypatch.setattr(tool_executor, "MAX_SNAPSHOT_BYTES", 64)
    limited = run(executor, context, "descriptive_statistics", {"columns": ["revenue"]})
    assert limited.status == "completed" and limited.data["limitation"] == "evidence_storage_limit"
    assert not limited.evidence
    with closing(storage.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM analytical_results").fetchone()[0] == 0

    def fail(*_):
        raise ImportValidationError("INTEGRITY_MISMATCH", "raw synthetic private path and credential")

    monkeypatch.setattr(storage, "load_frame", fail)
    error = run(executor, context, "profile_dataset")
    assert error.error.code == "evidence_unavailable" and "synthetic" not in error.model_dump_json()

    def unexpected(*_):
        raise RuntimeError("raw synthetic private path and credential")

    monkeypatch.setattr(storage, "load_frame", unexpected)
    error = run(executor, context, "descriptive_statistics")
    assert error.error.code == "tool_error" and "synthetic" not in error.model_dump_json()


def test_tool_evidence_does_not_change_workspace_history(workspace):
    storage, context, executor = workspace
    agent_result = run(executor, context, "profile_dataset")
    reference = agent_result.evidence[0]
    direct = AnalyticalEngine(storage).execute(StatisticsRequest(
        project_id=context.project_id, dataset_id=context.dataset_id, version_id=context.version_id,
    ))
    query = SimpleNamespace(project_id=context.project_id, dataset_id=context.dataset_id, version_id=None,
                            operation=None, page=1, page_size=10)
    with closing(storage.connect()) as db, db:
        analytical_results.insert(db, direct, "{}", direct.model_dump_json())
        rows, total = analytical_results.page(db, query)
        assert total == 1 and [row["id"] for row in rows] == [str(direct.id)]
        assert analytical_results.get(db, context.project_id, str(reference.result_id)) is None
        assert analytical_results.get(db, context.project_id, str(direct.id)) is not None
    assert executor.get_evidence(context, reference).id == reference.result_id
