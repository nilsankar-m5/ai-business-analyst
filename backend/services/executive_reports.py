"""Deterministic, scoped generation from previously saved calculations."""

from contextlib import closing
from datetime import UTC, datetime
import json
import re
from uuid import uuid4

from ai.agent.claim_validation import metrics
from ai.agent.contracts import EvidenceReference
from ai.agent.memory import safe_text
from ai.agent.tool_executor import ToolExecutor
from analytics.bi_contracts import BIResult
from analytics.contracts import DatasetScope, MAX_SNAPSHOT_BYTES
from database.migrations import write_transaction
from database.repositories import analytical_results, business_intelligence, reports
from services.import_validation import ImportValidationError
from services.application_settings import ApplicationSettings
from services.report_contracts import (
    SECTION_TITLES, ExecutiveReport, ReportEvidence, ReportFinding, ReportProvenance, ReportRequest, ReportSection,
)
from services.report_exports import render_report


_PRIVATE = re.compile(r"(?i)(?<![\w:])(?:[a-z]:[\\/]|\\\\[\w.-]+\\|/(?:home|users|tmp|var/tmp)/)[^\n\r<>\"']*")
_TOKEN = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16})\b")
_MODULE_SECTION = {"insights": "performance", "root_cause": "root_cause", "risk_assessment": "risk_assessment",
                   "opportunity_discovery": "opportunity_discovery"}


def scrub(value):
    if isinstance(value, str):
        return _PRIVATE.sub("[path removed]", _TOKEN.sub("[credential removed]", safe_text(value)))
    if isinstance(value, dict):
        return {scrub(key): scrub(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [scrub(item) for item in value]
    return value


def limited_text(value, length):
    return scrub(value)[:length]


def unique(values):
    return tuple(dict.fromkeys(values))


class ExecutiveReports:
    def __init__(self, storage, *, settings=None):
        self.storage = storage
        self.executor = ToolExecutor(storage)
        self.settings = settings if settings is not None else ApplicationSettings(connect=storage.connect)

    def create(self, scope: DatasetScope, request: ReportRequest):
        scope = DatasetScope.model_validate(scope.model_dump())
        request = ReportRequest.model_validate(request.model_dump())
        version = self.storage.get_version(scope.project_id, scope.dataset_id, scope.version_id)
        self.storage.load_frame(scope.project_id, scope.dataset_id, scope.version_id)
        assembly = _Assembly(scope, version["sha256"], self.executor, request)
        for source in sorted(dict.fromkeys(
            (item.kind, item.result_id) for item in request.sources
        ), key=lambda item: item[0] != "bi"):
            with closing(self.storage.connect()) as db:
                if source[0] == "bi":
                    row = business_intelligence.get(db, scope, source[1])
                    assembly.from_bi(source[1], row)
                else:
                    try:
                        result = analytical_results.get_scoped_result(
                            db, scope.project_id, scope.dataset_id, scope.version_id, str(source[1]), standalone_only=True,
                        )
                    except ValueError:
                        result = None
                    assembly.from_analytical(source[1], result)
        report = assembly.snapshot()
        payload = report.model_dump_json()
        if len(payload.encode("utf-8")) > MAX_SNAPSHOT_BYTES:
            raise ImportValidationError("REPORT_SIZE_LIMIT", "Select fewer saved results or sections.", 422)
        with closing(self.storage.connect()) as db, write_transaction(db):
            reports.insert(db, report, payload)
        return report

    def list(self, scope: DatasetScope, *, limit=20, offset=0):
        scope = DatasetScope.model_validate(scope.model_dump())
        if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 100 or not 0 <= offset <= 100000:
            raise ValueError("Invalid report page.")
        self.storage.get_version(scope.project_id, scope.dataset_id, scope.version_id)
        with closing(self.storage.connect()) as db:
            return tuple(dict(row) for row in reports.page(db, scope, limit, offset))

    def get(self, scope: DatasetScope, report_id):
        scope = DatasetScope.model_validate(scope.model_dump())
        with closing(self.storage.connect()) as db:
            row = reports.get(db, scope, report_id)
        if row is None:
            return None
        report = ExecutiveReport.model_validate_json(row["snapshot_json"])
        if report.scope != scope or report.version_sha256 != row["version_sha256"] or str(report.id) != row["id"]:
            return None
        return report

    def delete(self, scope: DatasetScope, report_id):
        scope = DatasetScope.model_validate(scope.model_dump())
        with closing(self.storage.connect()) as db, write_transaction(db):
            return reports.delete(db, scope, report_id)

    def get_evidence(self, scope: DatasetScope, report_id, evidence_id):
        report = self.get(scope, report_id)
        return next((item for item in report.evidence if str(item.reference.evidence_id) == str(evidence_id)), None) if report else None

    def export(self, scope: DatasetScope, report_id, format=None):
        report = self.get(scope, report_id)
        if report is None:
            raise ImportValidationError("REPORT_NOT_FOUND", "The report was not found.", 404)
        preferences = self.settings.get()
        return render_report(report, preferences.report_export_format if format is None else format,
                             group_numbers=preferences.group_report_numbers,
                             include_objective=preferences.include_objective_in_exports)


class _Assembly:
    def __init__(self, scope, version_hash, executor, request):
        self.scope, self.version_hash, self.executor, self.request = scope, version_hash, executor, request
        self.sources, self.evidence, self.limitations = [], {}, []
        self.items = {section: [] for section in SECTION_TITLES}
        self.identities = {}
        self.assumptions = []

    def checked_reference(self, snapshot):
        ref = EvidenceReference.from_analytics(snapshot)
        if (ref.project_id, ref.dataset_id, ref.version_id, ref.version_sha256) != (
            self.scope.project_id, self.scope.dataset_id, self.scope.version_id, self.version_hash,
        ):
            return None
        calc = snapshot.evidence.calculation
        params = dict(calc.parameters)
        if calc.operation == "kpi" and "formula" in calc.values:
            params["formula"] = calc.values["formula"]
        self.evidence.setdefault(ref.evidence_id, ReportEvidence(
            reference=ref, generated_at=snapshot.evidence.generated_at, operation=calc.operation,
            formula=calc.formula_id, method=calc.method, method_revision=calc.method_version, status=calc.status,
            filters=tuple(scrub(rule.model_dump(mode="json")) for rule in calc.filters), parameters=scrub(params),
            units=scrub(calc.units), denominator=calc.denominator,
            warnings=tuple(scrub(item.message) for item in calc.warnings),
        ))
        return ref

    def missing(self, kind, id_):
        self.sources.append(ReportProvenance(kind=kind, result_id=id_, status="unavailable"))
        self.limitations.append("A selected result is unavailable in this immutable dataset version.")

    def add(self, section, finding):
        group = self.items[section]
        primary = self.evidence[finding.evidence_ids[0]]
        parameters, dimensions = primary.parameters, finding.dimensions
        if primary.operation == "statistics" and finding.metric[-1:] in {("mean",), ("sum",), ("row_count",)}:
            # Selector and presentation options cannot alter a numeric mean, sum
            # or selected row count. Keep the originals in the evidence register.
            parameters = {}
            dimensions = {key: value for key, value in dimensions.items() if key != "parameters"}
        signature = (finding.origin, finding.kind, finding.metric, finding.value, finding.unit, finding.denominator,
                     primary.operation, primary.formula, primary.method_revision,
                     json.dumps((primary.filters, parameters, dimensions), sort_keys=True),
                     finding.text if finding.kind in {"recommendation", "interpretation", "hypothesis"} else None)
        if signature in self.identities:
            # The same fact can be selected via a BI report and a saved standalone
            # analysis. Prefer the richer BI placement when both are requested.
            prior_section, prior_finding = self.identities[signature]
            if section in self.request.sections and prior_section not in self.request.sections:
                self.items[prior_section].remove(prior_finding)
            else:
                return
        self.identities[signature] = (section, finding)
        self.assumptions.extend(finding.assumptions)
        self.limitations.extend(finding.limitations)
        group.append(finding)

    def from_analytical(self, id_, result):
        if result is None or result.id != id_:
            self.missing("analytical", id_)
            return
        ref = self.checked_reference(result)
        if ref is None:
            self.missing("analytical", id_)
            return
        calc = result.evidence.calculation
        rows = []
        if calc.status != "unavailable":
            # Keep series and group tables in the analysis workspace. Include selected
            # scalar summaries with their full calculation scope here.
            for item in metrics(result, ref):
                if item.value is None or (calc.operation == "trend" and len(item.metric) > 2):
                    continue
                if calc.operation == "statistics" and item.metric[-1] not in {"mean", "sum", "row_count"}:
                    continue
                rows.append(ReportFinding(
                    kind="observation", title=scrub(" / ".join(item.metric)), text="Saved analytical observation.",
                    evidence_ids=(ref.evidence_id,), metric=tuple(scrub(item.metric)), value=item.value, unit=scrub(item.unit),
                    denominator=item.denominator, dimensions=scrub(item.dimensions),
                ))
                if len(rows) == 12:
                    break
            if calc.operation == "outliers" and calc.values.get("potential_outlier_count") is not None:
                rows.append(ReportFinding(kind="observation", title="Potential outliers", text="The saved outlier rule flagged observations for review.",
                    evidence_ids=(ref.evidence_id,), metric=("potential_outlier_count",),
                    value=calc.values["potential_outlier_count"], unit="observations",
                    denominator=calc.values["valid_count"], limitations=("An outlier flag requires investigation.",)))
            if calc.operation == "correlation":
                for index, pair in enumerate(calc.values["pairs"][:12]):
                    if pair["coefficient"] is not None:
                        rows.append(ReportFinding(
                            kind="association", title=scrub(f"{pair['x']} and {pair['y']}"),
                            text="Saved pairwise association.", evidence_ids=(ref.evidence_id,),
                            metric=("pairs", str(index), "coefficient"), value=pair["coefficient"],
                            denominator=pair["observations"]["valid"],
                            limitations=("Association does not establish causation.",),
                        ))
        self.sources.append(ReportProvenance(kind="analytical", result_id=id_, generated_at=result.evidence.generated_at,
                                             status="included" if rows else "insufficient_data"))
        if not rows:
            self.limitations.append(f"The selected {calc.operation} snapshot did not supply a supported report finding.")
        for finding in rows:
            self.add("root_cause" if finding.kind == "association" else "performance", finding)

    def from_bi(self, id_, row):
        if row is None:
            self.missing("bi", id_)
            return
        try:
            result = BIResult.model_validate_json(row["result_json"])
        except ValueError:
            self.missing("bi", id_)
            return
        if (result.id != id_ or result.scope != self.scope or result.version_sha256 != self.version_hash or
                row["version_sha256"] != self.version_hash or result.module != row["module"]):
            self.missing("bi", id_)
            return
        captured = set()
        for item in result.evidence:
            snapshot = self.executor.get_scoped_evidence(self.scope, item.reference)
            if snapshot and self.checked_reference(snapshot) is not None:
                captured.add(item.reference.evidence_id)
        if len(captured) < len(result.evidence):
            self.limitations.append("Some supporting BI evidence was unavailable and its dependent findings were withheld.")
        findings = [item for item in result.findings if captured.issuperset(
            ref.evidence_id for ref in (item.evidence, *item.related_evidence))]
        self.sources.append(ReportProvenance(kind="bi", result_id=id_, module=result.module,
            status="included" if findings else "insufficient_data", generated_at=result.created_at))
        self.limitations.extend(scrub(item.message) for item in result.limitations)
        for item in findings:
            refs = unique(ref.evidence_id for ref in (item.evidence, *item.related_evidence))
            dimensions = dict(item.dimensions)
            if item.risk:
                dimensions["risk"] = item.risk.model_dump(mode="json")
            base = dict(title=scrub(item.title), evidence_ids=refs, metric=tuple(scrub(item.metric)), unit=scrub(item.unit),
                        denominator=item.denominator, dimensions=scrub(dimensions), assumptions=tuple(scrub(item.assumptions)),
                        limitations=tuple(scrub((*item.limitations, *(warning.message for warning in item.warnings)))))
            kind = "observation" if item.classification == "observed" else item.classification
            section = "methodology" if item.category == "quality" else _MODULE_SECTION[result.module]
            self.add(section, ReportFinding(kind=kind, text=scrub(item.fact), value=item.value, **base))
            if item.scenario:
                scenario = item.scenario
                self.add(section, ReportFinding(kind="hypothetical_scenario", text="Illustrative partial gap closure.",
                    value=scenario.illustrative_value, **{
                        **base, "unit": scrub(scenario.unit), "dimensions": scrub({
                            **dimensions, "scenario": scenario.model_dump(mode="json"),
                        }),
                    }))
            if item.recommendation:
                self.add("recommendations", ReportFinding(kind="recommendation", text=scrub(item.recommendation), **base))
        if self.request.include_validated_interpretation and result.interpretation_status == "validated":
            for item in result.interpretations:
                if item.evidence.evidence_id in captured:
                    self.add("recommendations" if item.category == "recommendation" else _MODULE_SECTION[result.module],
                             ReportFinding(kind=item.category, origin="ai_assisted", title="Saved validated AI interpretation",
                                           text=scrub(item.text), evidence_ids=(item.evidence.evidence_id,),
                                           metric=tuple(scrub(item.metric))))

    def snapshot(self):
        # Compact executive summary references existing findings instead of copying them.
        all_ids = tuple(self.evidence)
        highlights = [item for group in self.items.values() for item in group
                      if item.kind == "observation" and item.value is not None][:3]
        sections = []
        for section in self.request.sections:
            findings = self.items[section]
            narrative = ()
            ids = unique(ref for item in findings for ref in item.evidence_ids)
            if section == "summary" and highlights:
                narrative = tuple(f"{item.title} — {item.value}{' ' + item.unit if item.unit else ''} "
                                  f"[{item.evidence_ids[0]}]" for item in highlights)
                ids = unique(ref for item in highlights for ref in item.evidence_ids)
            elif section == "methodology" and all_ids:
                narrative = ("See the captured calculation methods, parameters and warnings.",)
                ids = unique((*ids, *all_ids))
            elif section == "evidence":
                ids = all_ids
            available = bool(findings or narrative or ids)
            sections.append(ReportSection(id=section, status="available" if available else "insufficient_evidence",
                narrative=narrative if available else ("Selected sources did not support this section.",),
                findings=tuple(findings), evidence_ids=ids))
        if self.request.period:
            self.assumptions.append("The reporting period labels this report. Each saved calculation retains its original period and filters.")
        self.limitations.extend(warning for item in self.evidence.values() for warning in item.warnings)
        if not all_ids:
            self.limitations.append("No in-scope supporting evidence was available.")
        return ExecutiveReport(id=uuid4(), scope=self.scope, version_sha256=self.version_hash,
            title=limited_text(self.request.title, 200), objective=limited_text(self.request.objective, 512),
            period=self.request.period, created_at=datetime.now(UTC), sources=tuple(self.sources), sections=tuple(sections),
            evidence=tuple(self.evidence.values()),
            methodology=("Assembled from previously saved version-scoped analytical and BI calculations.",
                         "Values from different metrics, units, filters and periods remain separate."),
            assumptions=unique(self.assumptions), limitations=unique(self.limitations))
