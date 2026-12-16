"""Checked numerical claims and evidence-only publication for analytical runs."""

from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from hashlib import sha256
import json
from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, JsonValue, StringConstraints, model_validator

from ai.agent.contracts import AgentContract, EvidenceReference
from analytics.contracts import AnalyticalWarning, Filter
from services.import_validation import ImportValidationError


Category = Literal["fact", "interpretation", "hypothesis", "recommendation", "assumption", "causal",
                   "forecast", "unsupported"]
FindingCode = Literal["malformed_candidate", "evidence_unavailable", "metric_mismatch", "unit_mismatch",
                      "denominator_mismatch", "value_mismatch", "unavailable_value", "unsupported_semantics",
                      "missing_verified_basis", "withheld"]
Key = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")]
Metric = Annotated[tuple[str, ...], Field(min_length=1, max_length=4)]
Number = int | FiniteFloat
Action = Literal["review_inputs", "monitor_metric"]


class NumericalClaim(AgentContract):
    category: Literal["fact"]
    key: Key
    metric: Metric
    value: Number
    unit: str | None
    denominator: Number | None
    decimals: Annotated[int, Field(ge=0, le=12)] | None = None


class AnalyticalClaim(AgentContract):
    category: Literal["interpretation", "hypothesis", "recommendation", "assumption", "causal",
                      "forecast", "unsupported"]
    key: Key | None = None
    action: Action | None = None


class ClaimEnvelope(AgentContract):
    claims: tuple[Annotated[NumericalClaim | AnalyticalClaim, Field(discriminator="category")], ...] = Field(
        max_length=16
    )


class MetricEvidence(AgentContract):
    reference: EvidenceReference
    metric: Metric
    operation: str
    formula: str
    method: str
    revision: str
    value: Number | None
    unit: str | None
    denominator: Number | None
    filters: tuple[Filter, ...]
    dimensions: dict[str, JsonValue]
    warnings: tuple[AnalyticalWarning, ...]

    @property
    def key(self):
        canonical = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False, allow_nan=False)
        return sha256(canonical.encode()).hexdigest()[:24]

    def offer(self):
        return {"key": self.key, "metric": self.metric, "unit": self.unit,
                "denominator": self.denominator, "value": self.value}


class ValidationFinding(AgentContract):
    index: Annotated[int, Field(ge=0)] | None = None
    category: Category | None = None
    code: FindingCode


class ValidatedSection(AgentContract):
    category: Literal["fact", "interpretation", "hypothesis", "recommendation"]
    text: str
    evidence: MetricEvidence


class ValidationReport(AgentContract):
    status: Literal["validated", "partial", "insufficient_evidence"]
    sections: tuple[ValidatedSection, ...]
    findings: tuple[ValidationFinding, ...]
    corrected: bool = False

    @model_validator(mode="after")
    def require_factual_basis(self):
        has_fact = any(section.category == "fact" for section in self.sections)
        if has_fact == (self.status == "insufficient_evidence"):
            raise ValueError("The report status must match the presence of verified facts.")
        return self


_COLUMN_VALUES = frozenset({
    "sum", "mean", "median", "minimum", "maximum", "range", "count", "unique_count",
    "sample_variance", "population_variance", "sample_standard_deviation", "population_standard_deviation",
    "interquartile_range", "coefficient_of_variation",
})
_SUMMARY_COUNTS = ("row_count", "column_count", "summarized_column_count", "missing_cells", "valid_cells")
_ACTIONS = {
    "review_inputs": "Recommendation: review the source inputs and exclusions for this metric.",
    "monitor_metric": "Recommendation: monitor this metric for comparable periods.",
}
_QUALIFIED = {
    "interpretation": "Interpretation: this observation describes the selected data and its calculation scope.",
    "hypothesis": "Hypothesis for investigation: check whether the observed pattern persists in comparable data.",
}


def metrics(snapshot, reference):
    """Enumerate documented analytical fields, never recursively search values."""
    calc = snapshot.evidence.calculation
    if calc.method_version != "1.0.0":
        return
    val = calc.values
    unit = calc.units.get("result")

    def entry(metric, value, *, measure_unit=unit, denominator=calc.denominator, row=None):
        dimensions = {"parameters": calc.parameters}
        warnings = list(calc.warnings)
        if row:
            dimensions.update({k: row[k] for k in ("start", "end", "labels", "row_count", "coverage_incomplete")
                               if k in row})
            if row.get("warnings"):
                warnings.extend(AnalyticalWarning.model_validate(item) for item in row["warnings"])
        return MetricEvidence(reference=reference, metric=metric, operation=calc.operation, formula=calc.formula_id,
                              method=calc.method, revision=calc.method_version,
                              value=value if calc.status != "unavailable" else None,
                              unit=measure_unit, denominator=denominator, filters=tuple(calc.filters),
                              dimensions=dimensions, warnings=tuple(warnings))

    if calc.operation == "statistics" and calc.formula_id == "descriptive_summary":
        for column, fields in val["columns"].items():
            observed = calc.observations.get(column)
            for key in sorted(fields.keys() & _COLUMN_VALUES):
                count = observed.valid if observed else None
                if key.startswith("sample_") and count is not None:
                    count = max(0, count - 1)
                yield entry(("columns", column, key), fields[key], measure_unit=(
                    "observations" if key in {"count", "unique_count"} else None
                ), denominator=count if key in {"mean", "coefficient_of_variation"} or
                            key.startswith(("sample_", "population_")) else None)
        for key in _SUMMARY_COUNTS:
            yield entry((key,), val[key], measure_unit="observations")
    elif calc.operation == "kpi":
        yield entry((calc.formula_id, "value"), val["value"])
    elif calc.operation in {"period_comparison", "trend"}:
        if calc.operation == "period_comparison":
            rows = [(key, val[key]) for key in ("baseline", "comparison")]
            change, relative = "absolute_difference", "percentage_difference"
            base = val["baseline"]["value"]
        else:
            rows = [(str(i), point) for i, point in enumerate(val["periods"], 1)]
            change, relative = "absolute_change", "percentage_change"
            base = next((row["value"] for _, row in rows if row["value"] is not None), None)
        for key, row in rows:
            yield entry((calc.operation, key, "value"), row["value"], measure_unit=row["units"].get("result"),
                        denominator=row["denominator"], row=row)
        yield entry((calc.operation, change), val[change],
                    measure_unit="percentage_points" if unit == "%" else unit)
        yield entry((calc.operation, relative), val[relative], measure_unit="%", denominator=base)
    elif calc.operation == "group_comparison":
        for row in val["groups"]:
            key = str(row["group_id"])
            yield entry(("groups", key, "value"), row["value"], measure_unit=row["units"].get("result"),
                        denominator=row["denominator"], row=row)
            yield entry(("groups", key, "contribution_percentage"), row["contribution_percentage"],
                        measure_unit="%", denominator=val["contribution_denominator"], row=row)


def matches(actual, proposed, decimals):
    actual, proposed = Decimal(str(actual)), Decimal(str(proposed))
    if decimals is None:
        return actual == proposed
    with localcontext() as context:
        context.prec = 340
        return actual.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_EVEN) == proposed


def fact_section(claim, evidence):
    metric = json.dumps(evidence.metric, ensure_ascii=False)
    inputs = evidence.dimensions["parameters"].get("metric")
    if isinstance(inputs, dict) and inputs.get("column"):
        metric += f" for {json.dumps(inputs['column'], ensure_ascii=False)}"
    number = str(claim.value) if claim.decimals is None else f"{Decimal(str(claim.value)):.{claim.decimals}f}"
    unit = f" {evidence.unit}" if evidence.unit else " (unit unspecified)"
    return ValidatedSection(category="fact", text=f"{metric} = {number}{unit}.", evidence=evidence)


class EvidenceValidator:
    def __init__(self, storage, executor):
        self.storage, self.executor = storage, executor

    def catalog(self, context, references, keys=()):
        try:
            version = self.storage.get_version(context.project_id, context.dataset_id, context.version_id)
            self.storage.load_frame(context.project_id, context.dataset_id, context.version_id)
        except (ImportValidationError, OSError):
            return {}
        catalog = {}
        for ref in references:
            if version["sha256"] != ref.version_sha256:
                continue
            snapshot = self.executor.get_evidence(context, ref)
            if snapshot:
                for item in metrics(snapshot, ref):
                    key = item.key
                    if not keys or key in keys:
                        catalog[key] = item
        return catalog

    def validate(self, envelope, catalog):
        sections, findings, facts = [], [], {}
        for i, claim in enumerate(envelope.claims):
            if not isinstance(claim, NumericalClaim):
                continue
            evidence = catalog.get(claim.key)
            error = self._numeric(claim, evidence)
            if error:
                findings.append(ValidationFinding(index=i, category="fact", code=error))
            elif claim.key not in facts:
                section = fact_section(claim, evidence)
                sections.append(section)
                facts[claim.key] = section
        for i, claim in enumerate(envelope.claims):
            if isinstance(claim, NumericalClaim):
                continue
            basis = facts.get(claim.key)
            text = _QUALIFIED.get(claim.category)
            if claim.category == "recommendation":
                text = _ACTIONS.get(claim.action)
            if not text or not basis:
                code = "missing_verified_basis" if text else "unsupported_semantics"
                findings.append(ValidationFinding(index=i, category=claim.category, code=code))
            else:
                section = ValidatedSection(category=claim.category, text=text, evidence=basis.evidence)
                if section not in sections:
                    sections.append(section)
        return tuple(sections), tuple(findings)

    @staticmethod
    def _numeric(claim, evidence):
        if evidence is None:
            return "evidence_unavailable"
        if evidence.metric != claim.metric:
            return "metric_mismatch"
        if evidence.unit != claim.unit:
            return "unit_mismatch"
        if evidence.denominator != claim.denominator:
            return "denominator_mismatch"
        if evidence.value is None:
            return "unavailable_value"
        if not matches(evidence.value, claim.value, claim.decimals):
            return "value_mismatch"
        return None
