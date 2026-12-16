from io import BytesIO
import hashlib
import json

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

import config
from analytics.contracts import KPIRequest, StatisticsRequest
from analytics.engine import AnalyticalEngine
from analytics.kpis import KPI_REGISTRY, evaluate_kpi
from analytics.statistics import categorical, numerical
from database import connection
from services.dataset_quality import DatasetQuality
from services.dataset_storage import DatasetStorage
from services.import_validation import ImportValidationError


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    for name in ("DATABASE_DIR", "ORIGINAL_DATA_DIR", "PROCESSED_DATA_DIR", "REPORTS_DIR", "CACHE_DIR", "LOGS_DIR"):
        monkeypatch.setattr(config, name, tmp_path / getattr(config, name).relative_to(config.STORAGE_DIR))
    monkeypatch.setattr(connection, "DATABASE_PATH", config.DATABASE_DIR / "analytics.db")
    connection.initialize_database()
    store = DatasetStorage(root=tmp_path / "datasets")
    source = (
        b"order,customer,revenue,cogs,units,region,currency\n"
        b"A,C1,100,20,2,East,USD\nA,C1,50,40,1,East,USD\nB,C1,150,60,3,West,USD\n"
        b"C,C2,100,80,4,West,USD\n"
    )
    project = store.create_project("Synthetic orders")["id"]
    dataset = store.import_dataset(project, BytesIO(source), "orders.csv").dataset
    return store, source, dict(project_id=project, dataset_id=dataset["id"], version_id=dataset["active_version_id"])


def test_numerical_conventions_and_multiple_modes():
    values, observed, warnings = numerical(pd.Series([1, 1, 3, 3, 7], name="amount"), [90, 10])
    assert observed.valid == observed.total == 5
    assert not warnings
    assert {key: values[key] for key in ("sum", "mean", "median", "minimum", "maximum", "range")} == {
        "sum": 15, "mean": 3, "median": 3, "minimum": 1, "maximum": 7, "range": 6,
    }
    assert values["modes"] == [1, 3]
    assert values["quartiles"] == {"q1": 1, "q2": 3, "q3": 3}
    assert values["interquartile_range"] == 2
    assert values["sample_variance"] == pytest.approx(6)
    assert values["population_variance"] == pytest.approx(4.8)
    assert values["sample_standard_deviation"] == pytest.approx(6 ** 0.5)
    assert values["population_standard_deviation"] == pytest.approx(4.8 ** 0.5)
    assert values["coefficient_of_variation"] == pytest.approx(6 ** 0.5 / 3)
    assert [item["value"] for item in values["percentiles"]] == pytest.approx([1, 5.4])


@pytest.mark.parametrize(("items", "valid", "missing", "invalid"), [
    ([], 0, 0, 0), ([None, "", np.nan], 0, 3, 0), ([8], 1, 0, 0),
    ([5, 5, 5], 3, 0, 0), ([1, "2", False, np.inf, -np.inf, np.nan, -1], 2, 1, 4),
])
def test_statistical_edge_cases(items, valid, missing, invalid):
    values, observations, warnings = numerical(pd.Series(items, dtype=object))
    assert (observations.valid, observations.missing, observations.invalid) == (valid, missing, invalid)
    json.dumps(values, allow_nan=False)
    if valid < 2:
        assert values["sample_variance"] is None
    if items == [5, 5, 5]:
        assert values["sample_variance"] == values["coefficient_of_variation"] == 0
    if not valid:
        assert values["mean"] is None and warnings


def test_extremes_and_categorical_frequency_denominators():
    values, _, warnings = numerical(pd.Series([1e308, 1e308, -1e308, -1e308]))
    assert values["sum"] == values["median"] == 0
    assert values["range"] is None and values["sample_variance"] is None
    assert any(issue.code == "NUMERIC_OVERFLOW" for issue in warnings)
    assert numerical(pd.Series([1e308, 1e308]))[0]["mean"] == 1e308
    data, count, _ = categorical(pd.Series(["East", "East", "West", 1, "1", True, None, " "], dtype=object), 2)
    assert data["unique_count"] == 5 and count.missing == 2
    assert data["most_frequent"][0]["value"] == "East"
    assert data["distribution"][0]["relative_frequency"] == pytest.approx(2 / 6)
    assert data["distribution"][0]["percentage"] == pytest.approx(100 * 2 / 6)
    assert data["omitted_observations"] == 3


@pytest.mark.parametrize(("identifier", "columns", "units", "expected"), [
    ("total_revenue", {"revenue": [40, 80]}, {"revenue": "USD"}, 120),
    ("total_cost", {"cost": [12, 13]}, {"cost": "USD"}, 25),
    ("gross_profit", {"revenue": [10, 90], "cogs": [1, 72]}, {"revenue": "USD", "cogs": "USD"}, 27),
    ("gross_profit_margin", {"revenue": [10, 90], "cogs": [1, 72]}, {"revenue": "USD", "cogs": "USD"}, 27),
    ("net_profit", {"net_income": [-1, 10]}, {"net_income": "USD"}, 9),
    ("net_profit_margin", {"net_income": [-1, 10], "revenue": [10, 90]}, {"net_income": "USD", "revenue": "USD"}, 9),
    ("total_quantity_sold", {"quantity": [4, 8]}, {"quantity": "items"}, 12),
    ("average_selling_price", {"revenue": [20, 200], "quantity": [1, 10]}, {"revenue": "USD", "quantity": "items"}, 20),
    ("average_order_value", {"revenue": [20, 40, 60], "order_id": ["A", "A", "B"]}, {"revenue": "USD"}, 60),
    ("order_count", {"order_id": [1, 2, 2]}, {}, 2),
    ("return_on_investment", {"investment_return": [30, 95], "investment": [25, 75]},
     {"investment_return": "USD", "investment": "USD"}, 25),
    ("total_output", {"output": [5, 10]}, {"output": "items"}, 15),
    ("total_resource_input", {"resource_input": [1, 2]}, {"resource_input": "hours"}, 3),
    ("productivity", {"output": [5, 10], "resource_input": [1, 2]}, {"output": "items", "resource_input": "hours"}, 5),
    ("defect_rate", {"defective": [1, 1], "inspected": [2, 8]}, {}, 20),
    ("completion_rate", {"completed": [1, 4], "eligible": [2, 8]}, {}, 50),
    ("average_processing_time", {"processing_time": [2, 6]}, {"processing_time": "minutes"}, 4),
    ("on_time_delivery_rate", {"on_time": [1, 2], "deliveries": [1, 5]}, {}, 50),
    ("capacity_utilization", {"used_capacity": [1, 8], "available_capacity": [2, 10]},
     {"used_capacity": "hours", "available_capacity": "hours"}, 75),
    ("unique_customer_count", {"customer_id": ["A", "A", "B"]}, {}, 2),
    ("revenue_per_customer", {"customer_id": ["A", "A", "B"], "revenue": [1, 3, 4]}, {"revenue": "USD"}, 4),
    ("repeat_customer_rate", {"customer_id": ["A", "A", "A", "B"], "order_id": [1, 1, 2, 3]}, {}, 50),
    ("conversion_rate", {"conversions": [1, 4], "opportunities": [5, 15]}, {}, 25),
    ("customer_acquisition_cost", {"acquisition_spend": [50, 250], "acquired_customers": [1, 4]},
     {"acquisition_spend": "USD"}, 60),
])
def test_kpi_formulas(identifier, columns, units, expected):
    mappings = {role: role for role in columns}
    request = KPIRequest(project_id="1" * 32, dataset_id="2" * 32, version_id="3" * 32,
                         kpi=identifier, grain="additive_records", units=units, mappings=mappings)
    value, _, _, observations, warnings = evaluate_kpi(KPI_REGISTRY[identifier], pd.DataFrame(columns), mappings, request)
    assert not warnings
    assert value == pytest.approx(expected)
    assert all(count.valid == count.total for count in observations.values())


def test_import_to_evidence_with_explicit_versions_and_source_integrity(workspace):
    store, source, scope = workspace
    quality = DatasetQuality(store)
    engine = AnalyticalEngine(store)
    request = StatisticsRequest(**scope, columns=["revenue", "region"], percentiles=[90])
    first = engine.execute(request)
    again = engine.execute(request)
    calc = first.evidence.calculation
    assert calc == again.evidence.calculation
    assert first.id != again.id and first.evidence.id != again.evidence.id
    assert first.evidence.result_id == first.id
    assert json.loads(first.model_dump_json())["evidence"]["calculation"]["values"]["columns"]["revenue"]["mean"] == 100
    assert calc.values["columns"]["revenue"]["sample_variance"] == pytest.approx(5000 / 3)
    assert calc.values["columns"]["region"]["distribution"][0]["count"] == 2
    assert calc.version_sha256 == hashlib.sha256(source).hexdigest()
    gross = KPIRequest(**scope, kpi="gross_profit_margin", grain="additive_records", mappings={"cogs": "cogs"},
                       units={"cogs": "USD"}, unit_columns={"revenue": "currency"})
    kpi = engine.execute(gross).evidence.calculation
    assert kpi.values["value"] == 50 and kpi.denominator == 400
    unsupported = engine.execute(gross.model_copy(update={"kpi": "net_profit", "mappings": {}, "units": {},
                                                           "unit_columns": {}})).evidence.calculation
    assert unsupported.status == "unavailable" and unsupported.warnings[0].code == "MISSING_ROLE"

    operations = [{"kind": "drop_columns", "columns": ["cogs"]}]
    args = (scope["project_id"], scope["dataset_id"])
    preview = quality.preview(*args, operations, scope["version_id"])
    child = quality.confirm(*args, operations, preview["preview_token"], confirmed=True, activate=True)
    assert engine.execute(request).evidence.calculation == calc
    child_calc = engine.execute(request.model_copy(update={"version_id": child["id"]})).evidence.calculation
    assert child_calc.version_sha256 == child["sha256"] != calc.version_sha256
    with pytest.raises(ImportValidationError, match="requested version"):
        engine.execute(gross.model_copy(update={"version_id": child["id"]}))
    assert store.verify_source(*args)
    with store.open_source(*args) as stream:
        assert stream.read() == source
    assert len(store.list_versions(*args)) == 2


def test_ambiguity_filters_units_and_scope(workspace):
    store, _, scope = workspace
    engine = AnalyticalEngine(store)
    quality = DatasetQuality(store)
    quality.correct_role(scope["project_id"], scope["dataset_id"], scope["version_id"], "cogs", "revenue")
    request = KPIRequest(**scope, kpi="total_revenue", grain="additive_records", units={"revenue": "USD"})
    assert engine.execute(request).evidence.calculation.warnings[0].code == "AMBIGUOUS_ROLE"
    payload = request.model_dump()
    payload["mappings"] = {"revenue": "revenue"}
    payload["filters"] = [{"column": "region", "operator": "equals", "value": "East"}]
    calculation = engine.execute(payload).evidence.calculation
    assert calculation.values["value"] == 150
    assert calculation.input_rows == 4 and calculation.selected_rows == 2
    assert calculation.input_columns == ["revenue", "region"]
    payload["filters"][0]["column"] = "missing column"
    with pytest.raises(ImportValidationError, match="requested version"):
        engine.execute(payload)
    with pytest.raises(ImportValidationError) as failure:
        engine.execute(request.model_copy(update={"project_id": "f" * 32}))
    assert failure.value.status == 404
    with pytest.raises(ValidationError):
        engine.execute({**request.model_dump(), "version_id": None})


@pytest.mark.parametrize(("identifier", "data", "units", "unit_columns", "code"), [
    ("gross_profit", {"revenue": [5], "cogs": [2]}, {"revenue": "USD", "cogs": "EUR"}, {}, "INCOMPATIBLE_UNITS"),
    ("total_revenue", {"revenue": [5, 2], "currency": ["USD", "EUR"]}, {}, {"revenue": "currency"}, "INCOMPATIBLE_UNITS"),
    ("total_revenue", {"revenue": [5]}, {}, {}, "MISSING_UNIT"),
    ("conversion_rate", {"conversions": [0], "opportunities": [0]}, {}, {}, "ZERO_DENOMINATOR"),
    ("conversion_rate", {"conversions": [3], "opportunities": [2]}, {}, {}, "INVALID_SUBSET"),
    ("total_cost", {"cost": [5, None]}, {"cost": "USD"}, {}, "INCOMPLETE_KPI_INPUT"),
    ("repeat_customer_rate", {"customer_id": ["A", "B"], "order_id": [1, 1]}, {}, {}, "INVALID_KPI_INPUT"),
])
def test_unavailable_metrics(identifier, data, units, unit_columns, code):
    definition = KPI_REGISTRY[identifier]
    mappings = {role: role for role in definition.required_roles}
    request = KPIRequest(project_id="1" * 32, dataset_id="2" * 32, version_id="3" * 32,
                         kpi=identifier, grain="additive_records", mappings=mappings, units=units,
                         unit_columns=unit_columns)
    value, _, _, _, warnings = evaluate_kpi(definition, pd.DataFrame(data), mappings, request)
    assert value is None and warnings[0].code == code


def test_integer_precision_and_negative_margin_denominator():
    values, observed, warnings = numerical(pd.Series([2 ** 53, 2 ** 53 + 1], dtype="int64"))
    assert values["sum"] == 2 ** 53 and observed.invalid == 1
    assert "INVALID_OBSERVATIONS" in {warning.code for warning in warnings}
    definition = KPI_REGISTRY["gross_profit_margin"]
    mappings = {"revenue": "revenue", "cogs": "cogs"}
    request = KPIRequest(project_id="1" * 32, dataset_id="2" * 32, version_id="3" * 32,
                         kpi=definition.identifier, grain="additive_records", mappings=mappings,
                         units={"revenue": "USD", "cogs": "USD"})
    value, denominator, _, _, warnings = evaluate_kpi(
        definition, pd.DataFrame({"revenue": [-5], "cogs": [1]}), mappings, request,
    )
    assert value is None and denominator == -5 and warnings[0].code == "NEGATIVE_DENOMINATOR"


def test_missing_artifact_error_is_sanitized(workspace, monkeypatch):
    store, _, scope = workspace

    def unreadable(*_):
        raise FileNotFoundError("synthetic-private-path")

    monkeypatch.setattr(store, "load_frame", unreadable)
    with pytest.raises(ImportValidationError) as failure:
        AnalyticalEngine(store).execute(StatisticsRequest(**scope))
    assert failure.value.code == "ANALYTICAL_ARTIFACT_UNAVAILABLE"
    assert "synthetic-private-path" not in str(failure.value)
