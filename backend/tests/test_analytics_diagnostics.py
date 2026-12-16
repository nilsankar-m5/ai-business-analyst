from io import BytesIO
import hashlib
import json

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

import config
from analytics.contracts import (
    ChartRequest, CorrelationRequest, Filter, GroupComparisonRequest, OutlierRequest, PeriodComparisonRequest, TrendRequest,
)
from analytics.engine import AnalyticalEngine
from analytics.selection import select_rows
from database import connection
from services.dataset_quality import DatasetQuality
from services.dataset_storage import DatasetStorage
from services.import_validation import ImportValidationError


SCOPE = {"project_id": "1" * 32, "dataset_id": "2" * 32, "version_id": "3" * 32}
TOTAL = {"kind": "aggregate", "aggregation": "sum", "column": "amount", "unit": "USD"}


def run(operation, frame, **parameters):
    from analytics.engine import DIAGNOSTICS
    request = operation(**{**SCOPE, **parameters})
    selected = select_rows(frame, request.filters)
    result = DIAGNOSTICS[request.operation](frame, selected, {}, request)
    json.dumps(result["values"], allow_nan=False)
    return result


@pytest.fixture
def dated():
    return pd.DataFrame({
        "date": ["2025-12-31", "2026-01-01", "2026-01-02", "2026-01-04", "2026-01-05", "2026-02-01", "2026-04-01"],
        "amount": [1, 0, 30, 10, 20, 60, 80], "cogs": [0, 0, 6, 4, 10, 30, 40],
    })


@pytest.mark.parametrize(("grain", "start", "expected"), [
    ("day", "2026-01-03", None), ("week", "2025-12-29", 41), ("month", "2026-01-01", 60),
    ("quarter", "2026-01-01", 120), ("year", "2026-01-01", 200),
])
def test_calendar_aggregation(dated, grain, start, expected):
    result = run(TrendRequest, dated, date_column="date", grain=grain, metric=TOTAL)
    point = next(row for row in result["values"]["periods"] if row["calendar"]["start"] == start)
    assert point["value"] == expected


def test_missing_and_zero_periods_moving_and_cumulative(dated):
    result = run(TrendRequest, dated, date_column="date", grain="day", moving_window=2,
                 period={"start": "2026-01-01", "end": "2026-01-07"}, metric=TOTAL)
    data = result["values"]
    assert [item["value"] for item in data["periods"]] == [0, 30, None, 10, 20, None]
    assert [item["moving_average"] for item in data["periods"]] == [None, 15, None, None, 15, None]
    assert [item["cumulative"] for item in data["periods"]] == [0, 30, None, None, None, None]
    assert data["periods"][1]["absolute_change"] == 30 and data["periods"][1]["percentage_change"] is None
    assert data["periods"][4]["percentage_change"] == 100
    assert data["lowest_period"] == "2026-01-01" and data["highest_period"] == "2026-01-02"
    assert data["direction"] == "rising" and data["increases"] == 2
    assert "MISSING_PERIOD" in {item.code for item in result["warnings"]}


def test_utc_boundaries_invalid_dates_and_period_limit():
    frame = pd.DataFrame({"date": ["2026-01-01T23:00:00-02:00", "01/02/2026", None], "amount": [5, 100, 100]})
    data = run(TrendRequest, frame, date_column="date", grain="day", metric=TOTAL)
    assert data["values"]["periods"][0]["start"] == "2026-01-02"
    assert data["values"]["periods"][0]["value"] == 5
    assert data["observations"]["dates"].invalid == data["observations"]["dates"].missing == 1
    with pytest.raises(ImportValidationError) as failure:
        run(TrendRequest, frame, date_column="date", grain="day", metric=TOTAL,
            period={"start": "2025-01-01", "end": "2027-01-01"})
    assert failure.value.code == "ANALYTICAL_PERIOD_LIMIT"


@pytest.mark.parametrize(("mode", "comparison", "expected"), [
    ("previous_period", {"start": "2026-01-05", "end": "2026-01-06"}, (10, 20)),
    ("month_over_month", {"start": "2026-02-01", "end": "2026-03-01"}, (60, 60)),
    ("quarter_over_quarter", {"start": "2026-04-01", "end": "2026-07-01"}, (120, 80)),
    ("year_over_year", {"start": "2026-01-01", "end": "2027-01-01"}, (1, 200)),
])
def test_standard_comparisons(dated, mode, comparison, expected):
    result = run(PeriodComparisonRequest, dated, date_column="date", mode=mode, comparison=comparison, metric=TOTAL)
    values = result["values"]
    assert (values["baseline"]["value"], values["comparison"]["value"]) == expected
    assert values["absolute_difference"] == expected[1] - expected[0]
    assert values["percentage_difference"] == pytest.approx(100 * (expected[1] - expected[0]) / expected[0])


@pytest.mark.parametrize("baseline", [0, -5])
def test_nonpositive_baseline(baseline):
    frame = pd.DataFrame({"date": ["2026-01-01", "2026-01-02"], "amount": [baseline, 5]})
    result = run(PeriodComparisonRequest, frame, date_column="date", mode="custom",
                 baseline={"start": "2026-01-01", "end": "2026-01-02"},
                 comparison={"start": "2026-01-02", "end": "2026-01-03"}, metric=TOTAL)
    assert result["values"]["absolute_difference"] == 5 - baseline
    assert result["values"]["percentage_difference"] is None
    assert "NONPOSITIVE_BASELINE" in {item.code for item in result["warnings"]}


def test_weighted_kpi_period_comparison(dated):
    metric = {"kind": "kpi", "kpi": "gross_profit_margin", "grain": "additive_records",
              "mappings": {"revenue": "amount", "cogs": "cogs"}, "units": {"revenue": "USD", "cogs": "USD"}}
    result = run(PeriodComparisonRequest, dated, date_column="date", mode="month_over_month",
                 comparison={"start": "2026-02-01", "end": "2026-03-01"}, metric=metric)
    assert result["values"]["baseline"]["value"] == pytest.approx(200 / 3)
    assert result["values"]["baseline"]["denominator"] == 60
    assert result["values"]["comparison"]["value"] == 50
    assert result["values"]["absolute_difference"] == pytest.approx(-50 / 3)
    assert {"UNEQUAL_PERIODS"} <= {item.code for item in result["warnings"]}


def test_correlations_pair_counts_and_tied_spearman():
    frame = pd.DataFrame({"x": [1, 2, 3, 4, None], "y": [2, 4, 6, 8, 7], "negative": [8, 6, 4, 2, 1],
                          "orthogonal": [1, -1, -1, 1, np.inf], "fixed": [1] * 5, "short": [1, 3, None, None, None]})
    data = run(CorrelationRequest, frame, columns=list(frame), method="pearson")["values"]
    assert data["matrix"][0][1:4] == pytest.approx([1, -1, 0])
    assert data["matrix"][0][4:] == [None, None]
    assert data["pairs"][2]["observations"] == {"total": 5, "valid": 4, "missing": 1, "invalid": 0, "excluded": 1}
    assert data["pairs"][3]["warning"] == "CONSTANT_COLUMN"
    assert data["pairs"][4]["warning"] == "INSUFFICIENT_PAIRS"
    ranks = pd.DataFrame({"x": [1, 1, 2, 3], "y": [1, 2, 2, 4]})
    data = run(CorrelationRequest, ranks, columns=["x", "y"], method="spearman")["values"]
    assert data["matrix"][0][1] == pytest.approx(5 / 6)


def test_groups_missing_rank_ties_contribution_and_units():
    frame = pd.DataFrame({"region": ["East", "East", "West", None], "amount": [3, 1, 4, 2],
                          "currency": ["USD", "USD", "EUR", "USD"], "segment": ["A", "A", "A", "B"]})
    keys = [{"column": "region"}, {"column": "segment"}]
    result = run(GroupComparisonRequest, frame, groups=keys, metric=TOTAL)
    rows = result["values"]["groups"]
    assert [row["value"] for row in rows] == [4, 4, 2]
    assert [row["rank"] for row in rows] == [1, 1, 2]
    assert [row["contribution_percentage"] for row in rows] == [40, 40, 20]
    assert rows[-1]["labels"][0]["kind"] == "missing"
    mixed = run(GroupComparisonRequest, frame, groups=keys, metric={**TOTAL, "unit": None, "unit_column": "currency"})
    assert [row["rank"] for row in mixed["values"]["groups"]] == [None] * 3
    assert "INCOMPATIBLE_UNITS" in {issue.code for issue in mixed["warnings"]}


def test_date_groups_and_group_limit(dated):
    result = run(GroupComparisonRequest, dated, groups=[{"column": "date", "grain": "month"}],
                 metric={"kind": "aggregate", "aggregation": "count"})
    assert [row["value"] for row in result["values"]["groups"]] == [1, 4, 1, 1]
    with pytest.raises(ImportValidationError) as failure:
        run(GroupComparisonRequest, pd.DataFrame({"category": [f"G{i}" for i in range(101)]}),
            groups=[{"column": "category"}], metric={"kind": "aggregate", "aggregation": "count"})
    assert failure.value.code == "ANALYTICAL_GROUP_LIMIT"


@pytest.mark.parametrize(("method", "threshold", "values", "reason"), [
    ("iqr", 1.5, [1, 2, 3, 4, 100], None), ("z_score", 2.0, [1, 2, 2, 3, 3, 100], None),
    ("iqr", 1.5, [1, 1, 1, 1, 100], "ZERO_IQR"), ("z_score", 2.0, [4, 4, 4], "ZERO_STANDARD_DEVIATION"),
])
def test_outliers_with_bounded_stable_references(method, threshold, values, reason):
    frame = pd.DataFrame({"amount": [None, *values]})
    result = run(OutlierRequest, frame, column="amount", method=method, threshold=threshold, sample_limit=1)
    if reason:
        assert result["status"] == "unavailable"
        assert reason in {item.code for item in result["warnings"]}
    else:
        data = result["values"]
        assert data["potential_outlier_count"] == 1
        assert data["potential_outlier_percentage"] == pytest.approx(100 / len(values))
        assert data["samples"] == [{"version_id": SCOPE["version_id"], "row_position": len(values), "value": 100}]


def test_typed_filters():
    frame = pd.DataFrame({"label": ["A", "a", "A", None, "B"], "amount": [1, 3, 5, 9, 7],
                          "date": ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-01", "01/01/2026"]})
    filters = [Filter(column="label", operator="in", value=["A", "B"]),
               Filter(column="amount", operator="gte", value=3),
               Filter(column="date", operator="date_range", value=["2026-01-01", "2026-01-04"])]
    assert select_rows(frame, filters).index.tolist() == [2]
    assert select_rows(frame, [Filter(column="label", operator="not_equals", value="A")]).index.tolist() == [1, 4]
    assert select_rows(frame, [Filter(column="label", operator="is_not_missing")]).index.tolist() == [0, 1, 2, 4]
    with pytest.raises(ImportValidationError, match="incompatible"):
        select_rows(frame, [Filter(column="amount", operator="gt", value="3")])


def chart_source(operation, **parameters):
    return {**SCOPE, "operation": operation, **parameters}


def test_chart_accuracy_sampling_and_configurations(dated):
    frame = dated.assign(region=["East"] * 3 + ["West"] * 4)
    trend = chart_source("trend", date_column="date", grain="month", metric=TOTAL)
    group = chart_source("group_comparison", groups=[{"column": "region"}], metric=TOTAL)
    corr = chart_source("correlation", columns=["amount", "cogs"])
    for kind, source, expected in [("line", trend, 5), ("bar", group, 2), ("pie", group, 2),
                                   ("doughnut", group, 2), ("heatmap", corr, 4)]:
        chart = run(ChartRequest, frame, chart_type=kind, source=source, title=kind)["values"]["chart"]
        assert len(chart["data"]) == expected and chart["axes"] and chart["series"]
        if kind == "line":
            assert [point["value"] for point in chart["data"]] == [1, 60, 60, None, 80]
        if kind == "pie":
            assert [point["value"] for point in chart["data"]] == [31, 170]
    scatter = run(ChartRequest, frame, chart_type="scatter", columns=["amount", "cogs"], title="Scatter", point_limit=3)
    assert [point["row_position"] for point in scatter["values"]["chart"]["data"]] == [0, 3, 6]
    assert scatter["observations"]["pairs"].valid == 7
    histogram = run(ChartRequest, frame, chart_type="histogram", columns=["amount"], title="Histogram", bins=2)
    assert [point["count"] for point in histogram["values"]["chart"]["data"]] == [5, 2]
    box = run(ChartRequest, frame, chart_type="box", columns=["amount"], title="Box")
    assert box["values"]["chart"]["data"] == [{"category": "amount", "minimum": 0, "q1": 5.5,
                                             "median": 20, "q3": 45, "maximum": 80}]
    unsuitable = run(ChartRequest, frame.assign(amount=lambda data: -data.amount), chart_type="pie", source=group, title="Pie")
    assert unsuitable["status"] == "unavailable" and unsuitable["values"]["chart"]["data"] == []
    for kind, options in (("line", {"source": group}), ("scatter", {"columns": ["amount"]}),
                          ("histogram", {"columns": ["amount"], "point_limit": 3})):
        with pytest.raises(ImportValidationError) as failure:
            run(ChartRequest, frame, chart_type=kind, title=kind, **options)
        assert failure.value.code == "INVALID_CHART_CONFIG"
    with pytest.raises(ImportValidationError) as failure:
        run(ChartRequest, frame, chart_type="line", source={**trend, "version_id": "4" * 32}, title="Cross version")
    assert failure.value.code == "INVALID_CHART_SCOPE"


def test_m7_import_to_diagnostics_chart_and_evidence(tmp_path, monkeypatch):
    for name in ("DATABASE_DIR", "ORIGINAL_DATA_DIR", "PROCESSED_DATA_DIR", "REPORTS_DIR", "CACHE_DIR", "LOGS_DIR"):
        monkeypatch.setattr(config, name, tmp_path / getattr(config, name).relative_to(config.STORAGE_DIR))
    monkeypatch.setattr(connection, "DATABASE_PATH", config.DATABASE_DIR / "diagnostics.db")
    connection.initialize_database()
    store = DatasetStorage(root=tmp_path / "datasets")
    project = store.create_project("Synthetic business")["id"]
    source = (
        b"date,region,amount,cogs,units\n2026-01-01,East,10,5,1\n2026-01-02,East,20,10,2\n"
        b"2026-01-31,West,30,15,3\n2026-02-01,West,40,20,4\n2026-02-02,West,200,100,20\n"
    )
    original = store.import_dataset(project, BytesIO(source), "monthly.csv").dataset
    args = project, original["id"]
    version = original["active_version_id"]
    scope = {"project_id": project, "dataset_id": original["id"], "version_id": version}
    engine = AnalyticalEngine(store)

    def execute(operation, **parameters):
        return engine.execute({**scope, "operation": operation, **parameters})

    trend = execute("trend", date_column="date", grain="month", metric=TOTAL)
    assert [row["value"] for row in trend.evidence.calculation.values["periods"]] == [60, 240]
    compare = execute("period_comparison", date_column="date", mode="month_over_month", metric=TOTAL,
                      comparison={"start": "2026-02-01", "end": "2026-03-01"})
    assert compare.evidence.calculation.values["percentage_difference"] == 300
    coeff = execute("correlation", columns=["amount", "units"]).evidence.calculation.values["matrix"][0][1]
    assert coeff == pytest.approx(1)
    groups = execute("group_comparison", groups=[{"column": "region"}], metric=TOTAL)
    assert [group["value"] for group in groups.evidence.calculation.values["groups"]] == [30, 270]
    flagged = execute("outliers", column="amount").evidence.calculation.values["samples"]
    assert flagged == [{"version_id": version, "row_position": 4, "value": 200}]
    chart_request = {"chart_type": "line", "title": "Sales", "source": {**scope, "operation": "trend",
                     "date_column": "date", "grain": "month", "metric": TOTAL}}
    chart = execute("chart", **chart_request)
    assert chart.chart_reference.version_id == version
    assert chart.chart_reference.evidence_ids == [chart.evidence.id]
    assert chart.evidence.calculation == execute("chart", **chart_request).evidence.calculation
    assert json.loads(chart.model_dump_json())["evidence"]["calculation"]["values"]["chart"]["data"][1]["value"] == 240

    operations = [{"kind": "drop_columns", "columns": ["units"]}]
    quality = DatasetQuality(store)
    preview = quality.preview(*args, operations)["preview_token"]
    child = quality.confirm(*args, operations, preview, confirmed=True, activate=True)
    assert execute("trend", date_column="date", grain="month", metric=TOTAL).evidence.calculation == trend.evidence.calculation
    with pytest.raises(ImportValidationError, match="requested version"):
        engine.execute({**scope, "version_id": child["id"], "operation": "correlation", "columns": ["amount", "units"]})
    assert store.verify_source(*args)
    with store.open_source(*args) as stream:
        assert stream.read() == source
    assert chart.evidence.calculation.version_sha256 == hashlib.sha256(source).hexdigest()


@pytest.mark.parametrize(("method", "expected"), [
    ("sum", 12), ("mean", 3), ("median", 3), ("min", 1), ("max", 5),
    ("count", 4), ("distinct_count", 3), ("std", (8 / 3) ** 0.5),
])
def test_grouped_aggregations_preserve_observation_counts(method, expected):
    frame = pd.DataFrame({"region": ["East"] * 5, "amount": [1, 3, 3, 5, None]})
    metric = {"kind": "aggregate", "column": "amount", "aggregation": method}
    row = run(GroupComparisonRequest, frame, groups=[{"column": "region"}], metric=metric)["values"]["groups"][0]
    assert row["value"] == pytest.approx(expected) and row["row_count"] == 5
    assert row["observations"]["amount"]["valid"] == 4


def test_group_margin_is_recomputed_and_not_a_contribution():
    frame = pd.DataFrame({"region": ["East", "East", "West"], "amount": [10, 90, 100], "cogs": [1, 81, 75]})
    metric = {"kind": "kpi", "kpi": "gross_profit_margin", "grain": "additive_records",
              "mappings": {"revenue": "amount", "cogs": "cogs"}, "units": {"revenue": "USD", "cogs": "USD"}}
    result = run(GroupComparisonRequest, frame, groups=[{"column": "region"}], metric=metric)
    groups = result["values"]["groups"]
    assert [row["value"] for row in groups] == [18, 25]
    assert [row["denominator"] for row in groups] == [100, 100]
    assert [row["rank"] for row in groups] == [2, 1]
    assert result["values"]["contribution_denominator"] is None


def test_chart_point_limit_and_extreme_histogram():
    points = pd.DataFrame({"x": np.arange(501), "y": np.arange(501)})
    chart = run(ChartRequest, points, chart_type="scatter", columns=["x", "y"], title="Limited")
    assert len(chart["values"]["chart"]["data"]) == 500 and chart["observations"]["pairs"].valid == 501
    assert chart["values"]["chart"]["data"][-1]["row_position"] == 500
    extremes = pd.DataFrame({"x": [-1e308, 0, 1e308]})
    chart = run(ChartRequest, extremes, chart_type="histogram", columns=["x"], title="Extreme", bins=2)
    assert [item["count"] for item in chart["values"]["chart"]["data"]] == [1, 2]
    with pytest.raises(ValidationError):
        CorrelationRequest(**SCOPE, columns=list("abcdefghijklm"))
