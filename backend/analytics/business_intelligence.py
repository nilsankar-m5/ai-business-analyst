"""Local intelligence bundles over the existing scoped analytical executor."""

from contextlib import closing
from datetime import UTC, datetime
import re
from uuid import uuid4

from ai.agent.claim_validation import metrics as evidence_metrics
from ai.agent.context import ContextInput
from ai.agent.contracts import AgentRequest, ExecutionContext, ToolCallRequest
from ai.agent.memory import safe_text
from ai.agent.state import ExecutionLimits
from ai.agent.token_budget import TokenPolicy
from ai.agent.tool_executor import ToolExecutor
from analytics.bi_contracts import BIEvidence, BIInterpretation, BILimitation, BIRequest, BIResult, Insight
from analytics import bi_modules
from analytics.contracts import MAX_SNAPSHOT_BYTES, AggregateMetric, DatasetScope, KPIMetric
from analytics.kpis import KPI_REGISTRY
from analytics.selection import VerifiedSelection
from database.migrations import write_transaction
from database.repositories import business_intelligence
from services.dataset_profiling import NUMERIC_ROLES, profile_dataset
from services.import_validation import ImportValidationError


_STATISTICS = {"sum": "sum", "mean": "mean", "median": "median", "min": "minimum", "max": "maximum",
               "std": "sample_standard_deviation", "distinct_count": "unique_count"}
_AI_OPERATIONS = {"statistics", "kpi", "trend", "period_comparison", "group_comparison"}


def _limitation(code, message, operation=None):
    return BILimitation(code=code, message=message, operation=operation)


def _scalar_fact(evidence, *, title, category, recommendation=None, limitations=()):
    unit = f" {evidence.unit}" if evidence.unit else ""
    return Insight(title=title, category=category, fact=f"{title}: {evidence.value}{unit}.",
                   evidence=evidence.reference, metric=evidence.metric, value=evidence.value, unit=evidence.unit,
                   denominator=evidence.denominator, dimensions=evidence.dimensions, warnings=evidence.warnings,
                   recommendation=recommendation, limitations=limitations)


class BusinessIntelligence:
    def __init__(self, storage, agent=None):
        self.storage = storage
        self.executor = ToolExecutor(storage)
        self.agent = agent

    def generate(self, scope: DatasetScope, request: BIRequest, *, ai_context: ExecutionContext | None = None):
        scope = DatasetScope.model_validate(scope.model_dump())
        request = BIRequest.model_validate(request.model_dump())
        version = self.storage.get_version(scope.project_id, scope.dataset_id, scope.version_id)
        report = _Insights(self.storage, self.executor, scope, request, version["sha256"])
        try:
            selection = VerifiedSelection.load(self.storage, scope)
        except (ImportValidationError, OSError):
            report.limitations.append(_limitation("dataset_unavailable", "The selected dataset version could not be read or verified."))
            status = "unavailable"
        else:
            report.build(selection)
            status = "complete" if report.findings else "insufficient_data" if report.evidence else "unavailable"
        interpretations, provider, model = (), None, None
        if request.interpret:
            interpretations, provider, model, limit = self._interpret(scope, request, ai_context, report)
            if limit:
                report.limitations.append(limit)
        result = BIResult(id=uuid4(), scope=scope, version_sha256=version["sha256"], module=request.module,
                          objective=safe_text(request.objective)[:512], status=status, created_at=datetime.now(UTC),
                          filters=request.filters,
                          evidence=tuple(report.evidence), findings=tuple(report.findings),
                          limitations=tuple(report.limitations), interpretations=interpretations,
                          interpretation_status=("validated" if interpretations else
                                                 "unavailable" if request.interpret else "not_requested"),
                          interpretation_provider=provider, interpretation_model=model)
        if len(result.model_dump_json().encode()) > MAX_SNAPSHOT_BYTES:
            raise ImportValidationError("BI_RESULT_LIMIT", "The scoped intelligence result exceeds the storage limit.", 422)
        with closing(self.storage.connect()) as db, write_transaction(db):
            business_intelligence.insert(db, result)
        return result

    def get_evidence(self, scope: DatasetScope, result_id, reference):
        result = self.get(scope, result_id)
        if result and any(item.reference == reference for item in result.evidence):
            return self.executor.get_scoped_evidence(scope, reference)
        return None

    def get(self, scope: DatasetScope, result_id):
        scope = DatasetScope.model_validate(scope.model_dump())
        with closing(self.storage.connect()) as db:
            row = business_intelligence.get(db, scope, result_id)
        if not row:
            return None
        result = BIResult.model_validate_json(row["result_json"])
        if (result.scope != scope or str(result.id) != row["id"] or result.module != row["module"] or
                result.version_sha256 != row["version_sha256"]):
            return None
        if result.status != "unavailable":
            try:
                version = self.storage.get_version(scope.project_id, scope.dataset_id, scope.version_id)
                self.storage.load_frame(scope.project_id, scope.dataset_id, scope.version_id)
            except (ImportValidationError, OSError):
                return None
            if version["sha256"] != result.version_sha256 or any(
                self.executor.get_scoped_evidence(scope, item.reference) is None for item in result.evidence
            ):
                return None
        return result

    def _interpret(self, scope, request, context, report):
        unavailable = _limitation("interpretation_unavailable", "Validated AI interpretation was unavailable. Deterministic findings are retained.")
        if self.agent is None or context is None:
            return (), None, None, unavailable
        try:
            context = ExecutionContext.model_validate(context.model_dump())
        except ValueError:
            return (), None, None, _limitation("interpretation_unauthorized", "A valid authorized AI execution context is required.")
        if (context.project_id, context.dataset_id, context.version_id) != (
            scope.project_id, scope.dataset_id, scope.version_id
        ) or context.conversation_id is not None:
            return (), None, None, _limitation("interpretation_scope_mismatch", "The AI execution must match the intelligence scope and be standalone.")
        supported = {item.reference for item in report.evidence if item.operation in _AI_OPERATIONS}
        # Preserve finding order and only transmit evidence already selected for this report.
        refs = tuple(dict.fromkeys(item.evidence for item in report.findings if item.evidence in supported))[:5]
        if not refs:
            return (), None, None, unavailable
        objective = {
            "insights": "summarize observed performance", "root_cause": "suggest investigations without causal attribution",
            "risk_assessment": "explain observed risk signals without prediction",
            "opportunity_discovery": "suggest pilots without promising gains",
        }[request.module]
        prompt = (f"Use the supplied evidence to {objective}. Include a supported numerical anchor "
                  "for any recommendation. Use only the supplied calculations. Objective: " + safe_text(request.objective))
        try:
            run = self.agent.run(AgentRequest(question=prompt), context,
                                 context_input=ContextInput(business_context=safe_text(request.business_context)[:2000],
                                                            existing_evidence=refs),
                                 evidence_only=True, concise=True, limits=ExecutionLimits(
                                     model_rounds=2, tool_calls=0, transient_retries=0, timeout_seconds=45),
                                 token_policy=TokenPolicy(reserved_output=512))
        except Exception:
            return (), context.provider, context.model, unavailable
        sections = tuple(BIInterpretation(category=section.category, text=section.text,
                                          evidence=section.evidence.reference, metric=section.evidence.metric)
                         for section in (run.validation.sections if run.validation else ())
                         if section.category in {"interpretation", "hypothesis", "recommendation"} and
                         section.evidence.reference in refs)
        return sections, context.provider, context.model, None if sections else unavailable


class _Insights:
    def __init__(self, storage, executor, scope, request, checksum):
        self.storage, self.executor, self.scope, self.request, self.checksum = storage, executor, scope, request, checksum
        self.evidence, self.findings, self.limitations = [], [], []

    def calculate(self, tool, *, extra_filters=(), **arguments):
        args = {**arguments, "filters": [rule.model_dump() for rule in self.request.filters] + list(extra_filters)}
        reply = self.executor.execute_scoped(
            self.scope, ToolCallRequest(call_id=uuid4(), name=tool, arguments=args), selection=self.selection,
        )
        if not reply.evidence:
            code = reply.error.code if reply.error else "evidence_unavailable"
            self.limitations.append(_limitation(code, "The requested calculation could not produce stored evidence.", tool))
            return None
        ref = reply.evidence[0]
        snapshot = self.executor.get_scoped_evidence(self.scope, ref)
        if snapshot is None or ref.version_sha256 != self.checksum:
            self.limitations.append(_limitation("evidence_unavailable", "The calculation could not be verified.", tool))
            return None
        calc = snapshot.evidence.calculation
        self.evidence.append(BIEvidence(reference=ref, operation=calc.operation, formula=calc.formula_id,
                                        method=calc.method, method_revision=calc.method_version,
                                        generated_at=snapshot.evidence.generated_at))
        if calc.status != "ok":
            for warning in calc.warnings[:5]:
                self.limitations.append(_limitation(warning.code, warning.message, tool))
            if not calc.warnings:
                self.limitations.append(_limitation("calculation_limited", "The calculation had incomplete or unavailable inputs.", tool))
        return snapshot, ref

    def build(self, selection):
        self.selection = selection
        _, frame, roles = selection.for_request(self.scope)
        profile = profile_dataset(frame, roles=roles, limits=self.storage.limits, top_values=0)
        cols = profile["columns"]
        words = set(re.findall(r"\w+", f"{self.request.objective} {self.request.business_context}".casefold()))
        measures = sorted(
            (col["name"] for col in cols if col["logical_type"] == "number" and col["effective_role"] in NUMERIC_ROLES),
            key=lambda name: (-len(words.intersection(re.findall(r"\w+", name.casefold()))), name.casefold()),
        )
        mapped = self.request.metrics or tuple(AggregateMetric(column=name, aggregation="mean") for name in measures[:2])
        if not mapped:
            self.limitations.append(_limitation("metric_mapping_required", "No eligible numeric measure was identified. Select a metric explicitly."))
        dates = self._dimension(cols, self.request.date_column, "datetime")
        groups = self._dimension(cols, self.request.group_column, "category")
        if self.request.module != "insights":
            eligible = []
            for metric in mapped:
                if isinstance(metric, KPIMetric):
                    definition = KPI_REGISTRY.get(metric.kpi)
                    if definition is None or not all(role in metric.mappings for role in definition.required_roles):
                        self.limitations.append(_limitation("kpi_mapping_required", "Explicit KPI role mappings are required."))
                        continue
                elif metric.column and metric.column not in frame.columns:
                    self.limitations.append(_limitation("metric_column_unavailable", "The mapped metric column is missing."))
                    continue
                eligible.append(metric)
            bi_modules.build(self, eligible, dates, groups)
            return
        columns = []
        for metric in mapped:
            if isinstance(metric, KPIMetric):
                definition = KPI_REGISTRY.get(metric.kpi)
                if definition is None or not all(role in metric.mappings for role in definition.required_roles):
                    self.limitations.append(_limitation("kpi_mapping_required", "Choose a registered KPI and explicitly map its required inputs.", "business_kpi"))
                    continue
                self._kpi(metric)
            elif metric.column and metric.column not in frame.columns:
                self.limitations.append(_limitation("metric_column_unavailable", "The mapped metric column is missing from this version."))
                continue
            elif metric.column in measures:
                columns.append(metric)
            self._comparisons(metric, dates, groups)
        if columns:
            self._descriptive(columns)
            self._anomalies(list(dict.fromkeys(metric.column for metric in columns))[:2])
        self._quality()
        if not self.findings:
            self.limitations.append(_limitation("insufficient_data", "Available evidence did not support a finding for this selection."))

    def _dimension(self, columns, name, role):
        if name:
            return name
        candidates = [column["name"] for column in columns if column["effective_role"] == role]
        if len(candidates) > 1:
            self.limitations.append(_limitation(f"ambiguous_{role}_mapping", f"Select an explicit {role} column to resolve ambiguity."))
        if not candidates and role == "datetime" and (self.request.period or self.request.baseline):
            self.limitations.append(_limitation("date_mapping_required", "A date column is required for the requested period."))
        return candidates[0] if len(candidates) == 1 else None

    def _kpi(self, metric):
        stored = self.calculate("business_kpi", **metric.model_dump(exclude={"kind"}))
        if stored:
            for value in evidence_metrics(*stored):
                if value.value is not None:
                    self.findings.append(_scalar_fact(value, title=metric.kpi.replace("_", " ").capitalize(), category="kpi"))

    def _descriptive(self, columns):
        stored = self.calculate("descriptive_statistics", columns=list(dict.fromkeys(metric.column for metric in columns)),
                                kind="numeric", frequency_limit=1)
        if not stored:
            return
        desired = {("columns", item.column, _STATISTICS.get(item.aggregation)) for item in columns
                   if item.aggregation in _STATISTICS}
        for measure in evidence_metrics(*stored):
            if measure.metric in desired and measure.value is not None:
                _, column, metric = measure.metric
                finding = _scalar_fact(measure, title=f"{metric.replace('_', ' ').capitalize()} of {column}",
                                       category="performance",
                                       limitations=("Descriptive statistics do not establish measurement units.",))
                if not self.request.metrics:
                    finding = finding.model_copy(update={"assumptions": ("Measure selected from numeric type and semantic role.",)})
                self.findings.append(finding)

    def _comparisons(self, metric, dates, groups):
        arguments = {"metric": metric.model_dump()}
        label = metric.kpi.replace("_", " ") if isinstance(metric, KPIMetric) else (
            f"{metric.aggregation} of {metric.column}" if metric.column else "record count")
        column = metric.column if isinstance(metric, AggregateMetric) else None
        if dates and dates != column:
            trend = self.calculate("historical_trend", **arguments, date_column=dates, grain=self.request.grain,
                                   period=self.request.period.model_dump() if self.request.period else None)
            self._change(trend, "trend", "absolute_change", "percentage_change", label)
            if self.request.baseline:
                comparison = self.calculate("period_comparison", **arguments, date_column=dates, mode="custom",
                                            baseline=self.request.baseline.model_dump(),
                                            comparison=self.request.comparison.model_dump())
                self._change(comparison, "period_comparison", "absolute_difference", "percentage_difference", label)
        if groups and groups != column:
            grouped = self.calculate("group_comparison", **arguments, groups=[{"column": groups}])
            if grouped:
                self._groups(grouped, label)

    def _change(self, stored, category, absolute, relative, label):
        if not stored:
            return
        for value in evidence_metrics(*stored):
            if value.metric == (category, absolute) and value.value is not None:
                self.findings.append(_scalar_fact(value, title=f"Observed change in {label}", category=category,
                    recommendation="Compare equivalent periods and check coverage before acting.",
                    limitations=("Observed change does not establish causation, significance or a forecast.",)))
            if category == "period_comparison" and value.metric == (category, relative) and value.value is not None:
                self.findings.append(_scalar_fact(value, title=f"Relative change in {label}", category=category))

    def _groups(self, stored, label):
        snapshot, _ = stored
        ranked = [row for row in snapshot.evidence.calculation.values["groups"] if row["rank"] is not None]
        if not ranked:
            return
        highest = min(row["rank"] for row in ranked)
        lowest = max(row["rank"] for row in ranked)
        if highest == lowest:
            self.limitations.append(_limitation("group_rank_tied", "Comparable groups have no distinct highest and lowest values.", "group_comparison"))
            return
        high = next(row for row in ranked if row["rank"] == highest)
        low = next(row for row in ranked if row["rank"] == lowest)
        extremes = {("groups", str(high["group_id"]), "value"): "Highest",
                    ("groups", str(low["group_id"]), "value"): "Lowest"}
        for value in evidence_metrics(*stored):
            side = extremes.get(value.metric)
            if side and value.value is not None:
                finding = _scalar_fact(value, title=f"{side} observed group {label}", category="group_comparison",
                                       recommendation="Check group sizes, mix and business targets.",
                                       limitations=("Numeric rank alone does not establish good or poor performance. One group is displayed per extreme.",))
                self.findings.append(finding)

    def _anomalies(self, columns):
        for column in columns:
            stored = self.calculate("outlier_detection", column=column, method="iqr", sample_limit=0)
            if not stored:
                continue
            snapshot, ref = stored
            calc = snapshot.evidence.calculation
            count = calc.values["potential_outlier_count"]
            if count:
                self.findings.append(Insight(title=f"Potential outliers in {column}", category="anomaly",
                    fact=f"The IQR rule flagged {count} observations.", evidence=ref, metric=("potential_outlier_count",),
                    value=count, unit="observations", denominator=calc.values["valid_count"], warnings=tuple(calc.warnings),
                    recommendation="Check source context before making corrections.",
                    limitations=("A potential outlier is neither an error nor evidence of fraud.",)))

    def _quality(self):
        stored = self.calculate("assess_data_quality")
        if not stored:
            return
        snapshot, ref = stored
        for index, issue in enumerate(snapshot.evidence.calculation.values["issues"][:5]):
            self.findings.append(Insight(title=issue["code"].replace("_", " ").capitalize(), category="quality",
                fact=issue["rationale"], evidence=ref, metric=("issues", str(index), "count"), value=issue["count"],
                dimensions={"columns": issue["columns"], "classification": issue["classification"]},
                recommendation=issue["recommended_action"], limitations=("Quality-rule counts can overlap.",)))
