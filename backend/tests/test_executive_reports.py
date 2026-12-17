"""Report assembly and exports using isolated saved analytics."""

from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
from uuid import uuid4

import pytest

from ai.agent.orchestrator import AgentOrchestrator
from analytics.bi_contracts import BIRequest
from analytics.business_intelligence import BusinessIntelligence
from analytics.contracts import AggregateMetric, StatisticsRequest, Filter, Period
from analytics.engine import AnalyticalEngine
from database.migrations import write_transaction
from database.repositories import analytical_results
from services.executive_reports import ExecutiveReports
from services.import_validation import ImportValidationError
from services.report_contracts import ExecutiveReport, ReportRequest, ReportSource
from test_agent_orchestrator import Connection, turn
from test_bi_modules import request as bi_request
from test_business_intelligence import fixture, imported, mocked_interpretation
from test_tool_executor import SOURCE, workspace


def save_statistics(storage, scope, **options):
    query = StatisticsRequest(**scope.model_dump(), columns=["revenue"], frequency_limit=1, **options)
    result = AnalyticalEngine(storage).execute(query)
    with closing(storage.connect()) as db, write_transaction(db):
        analytical_results.insert(db, result, query.model_dump_json(), result.model_dump_json())
    return ReportSource(kind="analytical", result_id=result.id)


def report_request(*sources, **options):
    return ReportRequest(title="Quarterly review", objective="Review observed revenue",
                         sources=sources, **options)


def get_section(report, id_):
    return next(section for section in report.sections if section.id == id_)


def test_consolidation_dedup_and_scope(workspace):
    storage, _, scope = fixture(workspace)
    direct = save_statistics(storage, scope)
    bi = BusinessIntelligence(storage).generate(scope, BIRequest(
        metrics=(AggregateMetric(column="revenue", aggregation="mean"),),
    ))
    root = BusinessIntelligence(storage).generate(scope, bi_request("root_cause", factor_columns=("cogs",)))
    risk = BusinessIntelligence(storage).generate(scope, bi_request("risk_assessment", direction="higher_is_better"))
    opportunity = BusinessIntelligence(storage).generate(scope, bi_request(
        "opportunity_discovery", direction="lower_is_better", scenario_fraction=0.25))
    service = ExecutiveReports(storage)
    report = service.create(scope, report_request(direct, direct, *(
        ReportSource(kind="bi", result_id=item.id) for item in (bi, root, risk, opportunity)
    ), period=Period(start="2026-01-01", end="2026-03-01")))
    assert len(report.sources) == 5
    performance = get_section(report, "performance").findings
    mean = [row for row in performance if row.metric == ("columns", "revenue", "mean")]
    assert len(mean) == 1 and mean[0].value == 150 and mean[0].denominator == 4
    assert any(item.value == -200 and item.unit == "USD" for item in get_section(report, "root_cause").findings)
    assert any(item.kind == "risk_signal" for item in get_section(report, "risk_assessment").findings)
    scenario = next(item for item in get_section(report, "opportunity_discovery").findings
                    if item.kind == "hypothetical_scenario")
    assert scenario.value == 400 and scenario.unit == "USD"
    assert get_section(report, "summary").narrative
    assert ExecutiveReport.model_validate_json(report.model_dump_json()) == report
    with storage.open_source(scope.project_id, scope.dataset_id) as stream:
        payload = stream.read()
    assert payload == SOURCE and sha256(payload).hexdigest() == report.version_sha256


def test_different_scope_and_incompatible_filters_stay_separate(workspace):
    storage, _, scope = fixture(workspace)
    plain = save_statistics(storage, scope)
    grouped = save_statistics(storage, scope, filters=[Filter(column="region", operator="equals", value="West")])
    service = ExecutiveReports(storage)
    report = service.create(scope, report_request(plain, grouped, sections=("performance", "opportunity_discovery")))
    assert {item.value for item in report.sections[0].findings if item.metric[-1] == "mean"} == {150, 250}
    assert report.sections[1].status == "insufficient_evidence"
    assert {len(item.filters) for item in report.evidence} == {0, 1}
    other = scope.model_copy(update={"project_id": storage.create_project("Foreign")["id"]})
    assert service.get(other, report.id) is None and not service.delete(other, report.id)
    assert service.get_evidence(other, report.id, report.evidence[0].reference.evidence_id) is None
    with pytest.raises(ImportValidationError, match="not found"):
        service.export(other, report.id, "html")


def test_comparison_results_keep_their_own_periods(workspace):
    storage, _, scope = fixture(workspace)
    intelligence = BusinessIntelligence(storage)
    first = intelligence.generate(scope, bi_request("root_cause"))
    second = intelligence.generate(scope, bi_request("root_cause",
        baseline=Period(start="2026-01-01", end="2026-01-03"),
        comparison=Period(start="2026-02-01", end="2026-02-03")))
    report = ExecutiveReports(storage).create(scope, report_request(
        ReportSource(kind="bi", result_id=first.id), ReportSource(kind="bi", result_id=second.id),
        sections=("root_cause",),
    ))
    rows = [item for item in report.sections[0].findings if item.metric == ("period_comparison", "absolute_difference")]
    assert [(item.value, item.dimensions["parameters"]["comparison"]["end"]) for item in rows] == [
        (-200, "2026-03-01"), (-200, "2026-02-03"),
    ]


def test_saved_report_survives_version_and_source_changes(workspace):
    storage, _, original_scope = fixture(workspace)
    source = save_statistics(storage, original_scope)
    reports = ExecutiveReports(storage)
    report = reports.create(original_scope, report_request(source))
    frame = storage.load_frame(original_scope.project_id, original_scope.dataset_id, original_scope.version_id)
    frame.loc[0, "revenue"] = 9900
    version = storage.save_version(original_scope.project_id, original_scope.dataset_id, original_scope.version_id, frame)
    scope = original_scope.model_copy(update={"version_id": version["id"]})
    assert reports.get(scope, report.id) is None and not reports.list(scope)
    missing = reports.create(scope, report_request(source))
    assert missing.sources[0].status == "unavailable" and not missing.evidence
    with closing(storage.connect()) as db, write_transaction(db):
        db.execute("DELETE FROM analytical_results WHERE id=?", (str(source.result_id),))
    reopened = ExecutiveReports(storage)
    assert reopened.get(original_scope, report.id) == report
    ref = report.evidence[0].reference.evidence_id
    assert reopened.get_evidence(original_scope, report.id, ref) == report.evidence[0]
    assert reopened.export(original_scope, report.id, "json").content
    assert reopened.list(original_scope)[0]["id"] == str(report.id)


def test_report_delete_keeps_datasets_and_bi_evidence(workspace):
    storage, _, scope = fixture(workspace)
    service = ExecutiveReports(storage)
    bi_service = BusinessIntelligence(storage)
    bi = bi_service.generate(scope, BIRequest())
    report = service.create(scope, report_request(ReportSource(kind="bi", result_id=bi.id)))
    assert service.delete(scope, report.id) and not service.delete(scope, report.id)
    assert service.get(scope, report.id) is None
    assert bi_service.get(scope, bi.id) == bi
    assert all(bi_service.get_evidence(scope, bi.id, item.reference) for item in bi.evidence)
    with storage.open_source(scope.project_id, scope.dataset_id) as data:
        assert data.read() == SOURCE


def test_validated_interpretation_requires_explicit_selection(workspace):
    storage, context, scope = fixture(workspace)
    connection = Connection()
    connection.replies = iter([lambda: mocked_interpretation(connection), turn(answer='{"claims":[]}')])
    intelligence = BusinessIntelligence(storage, AgentOrchestrator(storage, connection))
    bi = intelligence.generate(scope, BIRequest(interpret=True, objective="Review mean revenue",
        metrics=(AggregateMetric(column="revenue", aggregation="mean"),)), ai_context=context)
    ref = ReportSource(kind="bi", result_id=bi.id)
    service = ExecutiveReports(storage)
    original = service.create(scope, report_request(ref))
    selected = service.create(scope, report_request(ref, include_validated_interpretation=True))
    assert not any(item.origin == "ai_assisted" for s in original.sections for item in s.findings)
    assert any(item.origin == "ai_assisted" and item.kind == "recommendation"
               for item in get_section(selected, "recommendations").findings)
    assert len(connection.requests) == 2


def test_exports_escape_untrusted_values_and_use_safe_filename(workspace):
    storage, _, initial = fixture(workspace)
    scope = imported(storage, initial.project_id, b'revenue,segment\n100,"<script>alert(1)</script>"\n200,West\n')
    snapshot = save_statistics(storage, scope, filters=[Filter(column="segment", operator="equals",
                                                                value="<script>alert(1)</script>")])
    service = ExecutiveReports(storage)
    report = service.create(scope, ReportRequest(title="../[go](javascript:alert(1)) <img src=x onerror=alert(1)>",
        objective="Review password=hidden-secret and C:\\Users\\private\\db.sqlite",
        sources=(snapshot,)))
    outputs = {fmt: service.export(scope, report.id, fmt) for fmt in ("html", "markdown", "json")}
    for artifact in outputs.values():
        assert artifact.filename.startswith("executive-report-") and ".." not in artifact.filename
        assert b"<script>" not in artifact.content and b"<img" not in artifact.content
        assert b"hidden-secret" not in artifact.content and b"db.sqlite" not in artifact.content
        assert b"Explore. Experiment. Discover." in artifact.content
    assert b"@media print" in outputs["html"].content and b"&lt;script&gt;" in outputs["html"].content
    assert b"[go](javascript:" not in outputs["markdown"].content
    assert json.loads(outputs["json"].content)["report"]["schema_version"] == "1.0"
    with pytest.raises(ImportValidationError, match="Choose"):
        service.export(scope, report.id, "../../pdf")


def test_missing_results_do_not_create_findings(workspace):
    storage, _, scope = fixture(workspace)
    report = ExecutiveReports(storage).create(scope, report_request(ReportSource(kind="bi", result_id=uuid4())))
    assert all(item.status == "insufficient_evidence" for item in report.sections)
    assert not report.evidence and report.sources[0].status == "unavailable"
