"""Executive report v1 inputs, provenance and immutable snapshot schema."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, JsonValue, StringConstraints, model_validator

from ai.agent.contracts import EvidenceReference
from analytics.calendar import period_bounds
from analytics.contracts import Contract, DatasetScope, Period

SectionId = Literal["summary", "performance", "root_cause", "risk_assessment", "opportunity_discovery",
                    "recommendations", "methodology", "evidence"]
SECTION_TITLES = {
    "summary": "Executive Summary",
    "performance": "Business Performance and KPIs",
    "root_cause": "Root Cause Analysis",
    "risk_assessment": "Risk Assessment",
    "opportunity_discovery": "Opportunity Discovery",
    "recommendations": "Management Recommendations",
    "methodology": "Methodology, Data Quality and Limitations",
    "evidence": "Supporting Evidence",
}
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Objective = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]
SHA256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
SourceKind = Literal["analytical", "bi"]


class ReportSource(Contract):
    kind: SourceKind
    result_id: UUID


class ReportRequest(Contract):
    title: Title
    objective: Objective
    period: Period | None = None
    sources: tuple[ReportSource, ...] = Field(min_length=1, max_length=12)
    sections: tuple[SectionId, ...] = Field(default=tuple(SECTION_TITLES), min_length=1, max_length=8)
    include_validated_interpretation: bool = False

    @model_validator(mode="after")
    def validate_selection(self):
        if len(set(self.sections)) != len(self.sections):
            raise ValueError("Select each report section only once.")
        if self.period:
            period_bounds(self.period.start, self.period.end)
        return self


class ReportProvenance(ReportSource):
    status: Literal["included", "unavailable", "insufficient_data"]
    generated_at: AwareDatetime | None = None
    module: str | None = None


class ReportEvidence(Contract):
    reference: EvidenceReference
    generated_at: AwareDatetime
    operation: str
    formula: str
    method: str
    method_revision: str
    status: str
    filters: tuple[dict[str, JsonValue], ...]
    parameters: dict[str, JsonValue]
    units: dict[str, str]
    denominator: int | float | None
    warnings: tuple[str, ...]


class ReportFinding(Contract):
    kind: Literal["observation", "association", "potential_contributor", "risk_signal", "opportunity", "hypothesis",
                  "interpretation", "recommendation", "hypothetical_scenario"]
    origin: Literal["deterministic", "ai_assisted"] = "deterministic"
    title: str
    text: str
    evidence_ids: tuple[UUID, ...] = Field(min_length=1)
    metric: tuple[str, ...] = ()
    value: int | float | None = None
    unit: str | None = None
    denominator: int | float | None = None
    dimensions: dict[str, JsonValue] = Field(default_factory=dict)
    assumptions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


class ReportSection(Contract):
    id: SectionId
    status: Literal["available", "insufficient_evidence"]
    narrative: tuple[str, ...] = ()
    findings: tuple[ReportFinding, ...] = ()
    evidence_ids: tuple[UUID, ...] = ()


class ExecutiveReport(Contract):
    schema_version: Literal["1.0"] = "1.0"
    id: UUID
    scope: DatasetScope
    version_sha256: SHA256
    title: Title
    objective: Objective
    period: Period | None
    created_at: AwareDatetime
    sources: tuple[ReportProvenance, ...]
    sections: tuple[ReportSection, ...]
    evidence: tuple[ReportEvidence, ...]
    methodology: tuple[str, ...]
    assumptions: tuple[str, ...]
    limitations: tuple[str, ...]

    @model_validator(mode="after")
    def validate_evidence_scope(self):
        ids = {item.reference.evidence_id for item in self.evidence}
        expected = (self.scope.project_id, self.scope.dataset_id, self.scope.version_id, self.version_sha256)
        if len(ids) != len(self.evidence) or any(
            (ref.project_id, ref.dataset_id, ref.version_id, ref.version_sha256) != expected
            for ref in (item.reference for item in self.evidence)
        ):
            raise ValueError("Report evidence must match its immutable dataset scope.")
        for section in self.sections:
            if not ids.issuperset(section.evidence_ids) or any(
                not ids.issuperset(item.evidence_ids) for item in section.findings
            ):
                raise ValueError("Report findings must reference captured evidence.")
        return self
