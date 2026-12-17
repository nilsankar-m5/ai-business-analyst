"""Synthetic service-level BI verification."""

from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
from uuid import uuid4

import pytest

from ai.agent.orchestrator import AgentOrchestrator
from ai.exceptions import ProviderError
from analytics.bi_contracts import BIRequest, BIResult
from analytics.business_intelligence import BusinessIntelligence
from analytics.contracts import AggregateMetric, DatasetScope, Filter, KPIMetric, Period
from services.import_validation import ImportValidationError
from test_agent_orchestrator import Connection, call, turn
from test_tool_executor import KPI, SOURCE, workspace


def fixture(workspace):
    storage, context, _ = workspace
    scope = DatasetScope(project_id=context.project_id, dataset_id=context.dataset_id, version_id=context.version_id)
    return storage, context, scope


def test_bi_reuses_single_verified_load_and_persists_scoped_evidence(workspace, monkeypatch):
    storage, _, scope = fixture(workspace)
    original_loader = storage.load_frame
    calls = []

    def counted(*args):
        calls.append(args)
        return original_loader(*args)

    monkeypatch.setattr(storage, "load_frame", counted)
    service = BusinessIntelligence(storage)
    result = service.generate(scope, BIRequest(metrics=(
        AggregateMetric(column="revenue", aggregation="mean"),
        AggregateMetric(column="revenue", aggregation="sum"),
    )))
    assert calls == [(scope.project_id, scope.dataset_id, scope.version_id)]
    assert len(result.evidence) > 1
    assert {item.value for item in result.findings}.issuperset({150, 600})
    assert all(service.executor.get_scoped_evidence(scope, item.reference) for item in result.evidence)
    with storage.open_source(scope.project_id, scope.dataset_id) as source:
        assert source.read() == SOURCE


def imported(storage, project, source):
    row = storage.import_dataset(project, BytesIO(source), "synthetic-bi.csv").dataset
    return DatasetScope(project_id=project, dataset_id=row["id"], version_id=row["active_version_id"])


def test_financial_insights_with_known_period_and_group_metrics(workspace):
    storage, _, scope = fixture(workspace)
    service = BusinessIntelligence(storage)
    request = BIRequest(metrics=(AggregateMetric(column="revenue", aggregation="sum", unit="USD"),
                                 KPIMetric(**KPI)), date_column="date", group_column="region",
                        baseline=Period(start="2026-01-01", end="2026-02-01"),
                        comparison=Period(start="2026-02-01", end="2026-03-01"))
    result = service.generate(scope, request)
    assert result.status == "complete" and result.interpretation_status == "not_requested"
    assert any(f.category == "kpi" and f.value == 50 and f.unit == "%" for f in result.findings)
    assert any(f.category == "trend" and f.value == -200 and f.unit == "USD" for f in result.findings)
    assert any(f.category == "period_comparison" and f.value == -50 and f.denominator == 400 for f in result.findings)
    groups = [f for f in result.findings if f.category == "group_comparison" and f.unit == "USD"]
    assert {f.value for f in groups} == {100, 500}
    assert all(f.dimensions["labels"] for f in groups)
    assert {item.method_revision for item in result.evidence} == {"1.0.0"}
    assert BIResult.model_validate_json(result.model_dump_json()) == result == service.get(scope, result.id)
    ref = result.evidence[0].reference
    assert service.get_evidence(scope, result.id, ref).evidence.id == ref.evidence_id
    with storage.open_source(scope.project_id, scope.dataset_id) as stream:
        original = stream.read()
    assert original == SOURCE and sha256(original).hexdigest() == result.version_sha256


def test_nonfinancial_anomalies_and_quality_findings(workspace):
    storage, _, initial = fixture(workspace)
    scope = imported(storage, initial.project_id,
                     b"cycle_minutes,station\n1,A\n2,A\n3,A\n4,B\n5,B\n90,B\n,A\n")
    result = BusinessIntelligence(storage).generate(scope, BIRequest(
        objective="Review cycle_minutes", group_column="station",
        metrics=(AggregateMetric(column="cycle_minutes", aggregation="mean"),),
    ))
    assert any(item.category == "anomaly" and item.value == 1 and item.denominator == 6 for item in result.findings)
    assert any(item.category == "quality" and item.metric[-1] == "count" and item.value == 1 for item in result.findings)
    assert not any(item.category == "kpi" for item in result.findings)
    assert any(item.category == "performance" and item.value == 17.5 for item in result.findings)


def test_ambiguous_mappings_do_not_invent_kpis(workspace):
    storage, _, initial = fixture(workspace)
    scope = imported(storage, initial.project_id,
                     b"start_date,end_date,revenue,cost\n2026-01-01,2026-01-02,10,4\n2026-02-01,2026-02-02,20,5\n")
    result = BusinessIntelligence(storage).generate(scope, BIRequest(metrics=(
        KPIMetric(kpi="gross_profit_margin", grain="additive_records"),
        AggregateMetric(column="revenue", aggregation="sum"),
    )))
    assert not any(f.category in {"kpi", "trend"} for f in result.findings)
    codes = {item.code for item in result.limitations}
    assert {"kpi_mapping_required", "ambiguous_datetime_mapping"} <= codes


def test_missing_columns_and_filter_with_no_rows(workspace):
    storage, _, scope = fixture(workspace)
    result = BusinessIntelligence(storage).generate(scope, BIRequest(
        metrics=(AggregateMetric(column="missing_column", aggregation="mean"),),
        filters=(Filter(column="region", operator="equals", value="Not observed"),),
    ))
    assert result.status == "insufficient_data" and result.findings == ()
    assert "metric_column_unavailable" in {limit.code for limit in result.limitations}
    assert any(item.operation == "assess_data_quality" for item in result.limitations)


def test_shared_contracts_and_scope_isolation(workspace):
    storage, _, scope = fixture(workspace)
    service = BusinessIntelligence(storage)
    result = service.generate(scope, BIRequest())
    newer = storage.save_version(scope.project_id, scope.dataset_id, scope.version_id,
                                 storage.load_frame(scope.project_id, scope.dataset_id, scope.version_id))
    assert service.get(scope.model_copy(update={"version_id": newer["id"]}), result.id) is None
    other = storage.create_project("Other")["id"]
    foreign = scope.model_copy(update={"project_id": other})
    assert service.get(foreign, result.id) is None
    ref = result.evidence[0].reference
    assert service.executor.get_scoped_evidence(foreign, ref) is None
    assert service.get_evidence(foreign, result.id, ref) is None
    with pytest.raises(ImportValidationError):
        service.generate(foreign, BIRequest())
    with pytest.raises(ValueError):
        BIRequest(comparison=Period(start="2026-02-01", end="2026-03-01"))
    with closing(storage.connect()) as db:
        assert db.execute("SELECT count(*) FROM business_intelligence_results").fetchone()[0] == 1


def test_reopen_and_unavailable_integrity(workspace):
    storage, _, scope = fixture(workspace)
    service = BusinessIntelligence(storage)
    result = service.generate(scope, BIRequest())
    assert BusinessIntelligence(storage).get(scope, result.id) == result
    original = next(path for path in storage.root.rglob("*") if path.is_file() and path.read_bytes() == SOURCE)
    original.write_bytes(b"synthetic corruption")
    assert service.get(scope, result.id) is None
    unavailable = service.generate(scope, BIRequest())
    assert unavailable.status == "unavailable" and not unavailable.evidence


def mocked_interpretation(connection):
    messages, options = connection.requests[-1]
    assert options["tools"] == ()
    assert all('"schema":' not in message.content and '"untrusted_data":"quality"' not in message.content
               for message in messages)
    entries = [entry for msg in messages if msg.role == "user"
               for payload in [json.loads(msg.content)] if payload.get("untrusted_data") == "claim_metrics"
               for entry in payload["value"]]
    point = next(entry for entry in entries if entry["metric"] == ["columns", "revenue", "mean"])
    claims = [{"category": "fact", **point},
              {"category": "recommendation", "action": "review_inputs", "key": point["key"]},
              {"category": "causal", "key": point["key"]}]
    return turn(answer=json.dumps({"claims": claims}), provider=connection.provider)


def test_ai_uses_existing_evidence_and_withholds_unsupported_claims(workspace):
    storage, ctx, scope = fixture(workspace)
    connection = Connection()
    connection.replies = iter([lambda: mocked_interpretation(connection), turn(answer="malformed correction")])
    service = BusinessIntelligence(storage, AgentOrchestrator(storage, connection))
    result = service.generate(scope, BIRequest(metrics=(AggregateMetric(column="revenue", aggregation="mean"),),
                                               interpret=True, objective="Review mean revenue"), ai_context=ctx)
    assert result.interpretation_status == "validated"
    assert [item.category for item in result.interpretations] == ["recommendation"]
    assert result.interpretations[0].evidence in {item.reference for item in result.evidence}
    assert result.interpretation_provider == "ollama" and result.interpretation_model == "synthetic"
    assert not any(options["tools"] for _, options in connection.requests)


@pytest.mark.parametrize("failure", [ProviderError("ollama", "provider_unavailable"), turn(call())])
def test_ai_failure_and_unrequested_tool_preserve_deterministic_findings(workspace, failure):
    storage, ctx, scope = fixture(workspace)
    connection = Connection(failure)
    service = BusinessIntelligence(storage, AgentOrchestrator(storage, connection))
    result = service.generate(scope, BIRequest(interpret=True), ai_context=ctx)
    assert result.findings and result.interpretation_status == "unavailable" and not result.interpretations
    assert len(connection.requests) == 1
    with closing(storage.connect()) as db:
        assert db.execute("SELECT count(*) FROM analytical_results").fetchone()[0] == len(result.evidence)


def test_cloud_authorization_and_provider_pinning(workspace):
    storage, ctx, scope = fixture(workspace)
    connection = Connection(turn(answer='{"claims":[]}', provider="openai"),
                            turn(answer='{"claims":[]}', provider="openai"), provider="openai")
    service = BusinessIntelligence(storage, AgentOrchestrator(storage, connection))
    denied = ctx.model_copy(update={"provider": "openai"})
    request = BIRequest(interpret=True)
    assert service.generate(scope, request, ai_context=denied).interpretation_status == "unavailable"
    assert not connection.requests
    allowed = denied.model_copy(update={"cloud_authorized": True, "request_id": uuid4()})
    result = service.generate(scope, request, ai_context=allowed)
    assert result.status == "complete" and result.interpretation_status == "unavailable"
    assert all(options["allow_cloud"] and options["expected_connection"] == ("openai", "synthetic")
               for _, options in connection.requests)
