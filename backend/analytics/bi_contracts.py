"""Shared, scoped contracts for business intelligence modules."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, JsonValue, StringConstraints, model_validator

from ai.agent.contracts import EvidenceReference
from analytics.contracts import AnalyticalWarning, Contract, DatasetScope, Filter, Grain, Metric, Name, Period


Module = Literal["insights", "root_cause", "risk_assessment", "opportunity_discovery"]
Category = Literal["kpi", "performance", "trend", "period_comparison", "group_comparison", "anomaly", "quality",
                   "contribution", "association", "concentration", "variability", "performance_gap"]
Objective = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]
MetricPath = Annotated[tuple[str, ...], Field(min_length=1, max_length=4)]
Direction = Literal["higher_is_better", "lower_is_better"]


class RiskThresholds(Contract):
    deterioration_percent: Annotated[float, Field(gt=0)] | None = None
    concentration_percent: Annotated[float, Field(gt=0, le=100)] | None = None
    variability_ratio: Annotated[float, Field(gt=0)] | None = None


class BIRequest(Contract):
    module: Module = "insights"
    objective: Objective = "Summarize observed business performance and data quality."
    business_context: Annotated[str, StringConstraints(max_length=2000)] = ""
    metrics: tuple[Metric, ...] = Field(default=(), max_length=2)
    date_column: Name | None = None
    group_column: Name | None = None
    grain: Grain = "month"
    period: Period | None = None
    baseline: Period | None = None
    comparison: Period | None = None
    filters: tuple[Filter, ...] = Field(default=(), max_length=20)
    interpret: bool = False
    direction: Direction | None = None
    factor_columns: tuple[Name, ...] = Field(default=(), max_length=4)
    risk_thresholds: RiskThresholds = Field(default_factory=RiskThresholds)
    scenario_fraction: Annotated[float, Field(gt=0, le=1)] | None = None

    @model_validator(mode="after")
    def paired_comparison(self):
        if (self.baseline is None) != (self.comparison is None):
            raise ValueError("Provide both baseline and comparison periods.")
        return self


class BIEvidence(Contract):
    reference: EvidenceReference
    operation: str
    formula: str
    method: str
    method_revision: str
    generated_at: AwareDatetime


class RiskAssessment(Contract):
    method: str
    threshold: float | None = None
    classification: Literal["elevated", "unclassified"] = "unclassified"


class OpportunityScenario(Contract):
    kind: Literal["hypothetical"] = "hypothetical"
    baseline: int | float
    benchmark: int | float
    gap_fraction: Annotated[float, Field(gt=0, le=1)]
    illustrative_value: int | float
    unit: str | None = None


class Insight(Contract):
    title: str
    category: Category
    fact: str
    evidence: EvidenceReference
    metric: MetricPath
    value: int | float
    unit: str | None = None
    denominator: int | float | None = None
    dimensions: dict[str, JsonValue] = Field(default_factory=dict)
    interpretation: str | None = None
    implication: str | None = None
    recommendation: str | None = None
    warnings: tuple[AnalyticalWarning, ...] = ()
    assumptions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    classification: Literal["observed", "association", "potential_contributor", "risk_signal", "opportunity"] = "observed"
    related_evidence: tuple[EvidenceReference, ...] = Field(default=(), max_length=4)
    risk: RiskAssessment | None = None
    scenario: OpportunityScenario | None = None


class BILimitation(Contract):
    code: str
    message: str
    operation: str | None = None


class BIInterpretation(Contract):
    category: Literal["interpretation", "hypothesis", "recommendation"]
    text: str
    evidence: EvidenceReference
    metric: MetricPath


class BIResult(Contract):
    id: UUID
    scope: DatasetScope
    version_sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    module: Module
    objective: Objective
    status: Literal["complete", "insufficient_data", "unavailable"]
    created_at: AwareDatetime
    filters: tuple[Filter, ...] = ()
    evidence: tuple[BIEvidence, ...] = ()
    findings: tuple[Insight, ...] = ()
    limitations: tuple[BILimitation, ...] = ()
    interpretation_status: Literal["not_requested", "validated", "unavailable"] = "not_requested"
    interpretation_provider: Literal["ollama", "openai"] | None = None
    interpretation_model: str | None = None
    interpretations: tuple[BIInterpretation, ...] = ()

    @model_validator(mode="after")
    def evidence_ownership(self):
        refs = {item.reference for item in self.evidence}
        scope = self.scope
        if any((ref.project_id, ref.dataset_id, ref.version_id, ref.version_sha256) !=
               (scope.project_id, scope.dataset_id, scope.version_id, self.version_sha256) for ref in refs):
            raise ValueError("BI evidence must match the trusted immutable scope.")
        if any(item.evidence not in refs for item in (*self.findings, *self.interpretations)):
            raise ValueError("Every finding requires registered evidence.")
        if any(ref not in refs for item in self.findings for ref in item.related_evidence):
            raise ValueError("Supporting references must belong to the report.")
        if (self.status == "complete") != bool(self.findings):
            raise ValueError("A complete BI result requires a finding.")
        if (self.interpretation_status == "validated") != bool(self.interpretations):
            raise ValueError("A validated interpretation requires supported sections.")
        return self
