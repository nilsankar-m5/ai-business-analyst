"""Request and evidence schemas for local analytics and future adapters."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, JsonValue, StringConstraints


MAX_SNAPSHOT_BYTES = 2_000_000


Name = Annotated[str, StringConstraints(min_length=1, max_length=512)]
Id = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Scalar = Annotated[str, StringConstraints(max_length=512)] | int | float | bool


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)


class Filter(Contract):
    column: Name
    operator: Literal[
        "equals", "not_equals", "in", "gt", "gte", "lt", "lte", "date_range", "is_missing", "is_not_missing"
    ]
    value: Scalar | Annotated[list[Scalar], Field(min_length=1, max_length=50)] | None = None


class DatasetScope(Contract):
    project_id: Id
    dataset_id: Id
    version_id: Id


class Scope(DatasetScope):
    filters: list[Filter] = Field(default_factory=list, max_length=20)


class StatisticsRequest(Scope):
    operation: Literal["statistics"] = "statistics"
    columns: list[Name] = Field(default_factory=list, max_length=500)
    kind: Literal["auto", "numeric", "categorical"] = "auto"
    percentiles: list[Annotated[float, Field(ge=0, le=100)]] = Field(default_factory=list, max_length=20)
    frequency_limit: int = Field(default=20, ge=1, le=100)


class KPIRequest(Scope):
    operation: Literal["kpi"] = "kpi"
    kpi: Label
    mappings: dict[Label, Name] = Field(default_factory=dict, max_length=10)
    units: dict[Label, Label] = Field(default_factory=dict, max_length=10)
    unit_columns: dict[Label, Name] = Field(default_factory=dict, max_length=10)
    grain: Literal["additive_records", "one_row_per_order"]


Grain = Literal["day", "week", "month", "quarter", "year"]
Day = Annotated[str, StringConstraints(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]
Aggregation = Literal["sum", "mean", "median", "min", "max", "count", "distinct_count", "std"]


class AggregateMetric(Contract):
    kind: Literal["aggregate"] = "aggregate"
    aggregation: Aggregation
    column: Name | None = None
    unit: Label | None = None
    unit_column: Name | None = None


class KPIMetric(Contract):
    kind: Literal["kpi"] = "kpi"
    kpi: Label
    mappings: dict[Label, Name] = Field(default_factory=dict, max_length=10)
    units: dict[Label, Label] = Field(default_factory=dict, max_length=10)
    unit_columns: dict[Label, Name] = Field(default_factory=dict, max_length=10)
    grain: Literal["additive_records", "one_row_per_order"]


Metric = Annotated[AggregateMetric | KPIMetric, Field(discriminator="kind")]


class Period(Contract):
    start: Day
    end: Day


class TrendRequest(Scope):
    operation: Literal["trend"] = "trend"
    date_column: Name
    grain: Grain
    period: Period | None = None
    metric: Metric
    moving_window: int = Field(default=3, ge=2, le=52)


class PeriodComparisonRequest(Scope):
    operation: Literal["period_comparison"] = "period_comparison"
    date_column: Name
    mode: Literal["previous_period", "month_over_month", "quarter_over_quarter", "year_over_year", "custom"]
    comparison: Period
    baseline: Period | None = None
    metric: Metric


class CorrelationRequest(Scope):
    operation: Literal["correlation"] = "correlation"
    columns: list[Name] = Field(min_length=2, max_length=12)
    method: Literal["pearson", "spearman"] = "pearson"


class GroupKey(Contract):
    column: Name
    grain: Grain | None = None


class GroupComparisonRequest(Scope):
    operation: Literal["group_comparison"] = "group_comparison"
    groups: list[GroupKey] = Field(min_length=1, max_length=3)
    metric: Metric


class OutlierRequest(Scope):
    operation: Literal["outliers"] = "outliers"
    column: Name
    method: Literal["iqr", "z_score"] = "iqr"
    threshold: float | None = Field(default=None, gt=0, le=100)
    sample_limit: int = Field(default=20, ge=0, le=100)


ChartSource = Annotated[TrendRequest | GroupComparisonRequest | CorrelationRequest, Field(discriminator="operation")]


class ChartRequest(Scope):
    operation: Literal["chart"] = "chart"
    chart_type: Literal["line", "bar", "scatter", "pie", "doughnut", "histogram", "box", "heatmap"]
    title: Label
    source: ChartSource | None = None
    columns: list[Name] = Field(default_factory=list, max_length=2)
    units: dict[Name, Label] = Field(default_factory=dict, max_length=2)
    bins: int | None = Field(default=None, ge=2, le=50)
    point_limit: int | None = Field(default=None, ge=1, le=500)


Operation = Literal["statistics", "kpi", "trend", "period_comparison", "correlation", "group_comparison", "outliers", "chart"]
Request = Annotated[
    StatisticsRequest | KPIRequest | TrendRequest | PeriodComparisonRequest | CorrelationRequest
    | GroupComparisonRequest | OutlierRequest | ChartRequest,
    Field(discriminator="operation"),
]


class AnalyticalWarning(Contract):
    code: str
    message: str
    column: str | None = None


class Observations(Contract):
    total: int
    valid: int
    missing: int
    invalid: int
    excluded: int


EvidenceOperation = Operation | Literal["profile", "quality"]


class Calculation(Contract):
    status: Literal["ok", "partial", "unavailable"]
    project_id: Id
    dataset_id: Id
    version_id: Id
    version_sha256: str
    operation: EvidenceOperation
    formula_id: str
    method: str
    method_version: str = "1.0.0"
    input_columns: list[str]
    filters: list[Filter]
    parameters: dict[str, JsonValue]
    units: dict[str, str]
    denominator: int | float | None = None
    values: dict[str, JsonValue]
    observations: dict[str, Observations]
    input_rows: int
    selected_rows: int
    warnings: list[AnalyticalWarning] = Field(default_factory=list)


class Evidence(Contract):
    id: UUID
    result_id: UUID
    generated_at: datetime
    calculation: Calculation


class ChartReference(Contract):
    dataset_id: Id
    version_id: Id
    evidence_ids: list[UUID]


class AnalyticalResult(Contract):
    id: UUID
    evidence: Evidence
    chart_reference: ChartReference | None = None
