from hashlib import sha256
import json

import pytest

from ai.agent.orchestrator import AgentOrchestrator
from ai.exceptions import ProviderError
from analytics.bi_contracts import BIRequest, BIResult, RiskThresholds
from analytics.business_intelligence import BusinessIntelligence
from analytics.contracts import AggregateMetric, Filter, Period
from test_agent_orchestrator import Connection, turn
from test_business_intelligence import fixture
from test_tool_executor import SOURCE, workspace


WINDOWS = {"baseline": Period(start="2026-01-01", end="2026-02-01"),
           "comparison": Period(start="2026-02-01", end="2026-03-01")}
REVENUE = AggregateMetric(column="revenue", aggregation="sum", unit="USD")


def request(module, metric=REVENUE, **options):
    return BIRequest(module=module, metrics=(metric,), date_column="date", group_column="region",
                     **{**WINDOWS, **options})


def test_root_cause_reconciles_additive_segments_and_labels_association(workspace):
    storage, _, scope = fixture(workspace)
    service = BusinessIntelligence(storage)
    result = service.generate(scope, request("root_cause", factor_columns=("cogs",)))
    assert result.status == "complete"
    overall = next(f for f in result.findings if f.category == "period_comparison")
    parts = [f for f in result.findings if f.category == "contribution"]
    assert len(parts) == 2 and sum(f.value for f in parts) == overall.value == -200
    assert all(f.classification == "potential_contributor" and f.unit == "USD" for f in parts)
    assert all(len(f.related_evidence) == 2 and f.dimensions["additive"] for f in parts)
    pair = next(f for f in result.findings if f.category == "association")
    assert pair.denominator == 4 and abs(pair.value) <= 1 and "does not establish causation" in pair.limitations[0]
    for ref in parts[0].related_evidence:
        assert service.get_evidence(scope, result.id, ref).evidence.id == ref.evidence_id
    with storage.open_source(scope.project_id, scope.dataset_id) as stream:
        original = stream.read()
    assert original == SOURCE and sha256(original).hexdigest() == result.version_sha256


def test_root_cause_nonadditive_and_missing_periods(workspace):
    storage, _, scope = fixture(workspace)
    service = BusinessIntelligence(storage)
    result = service.generate(scope, request("root_cause", AggregateMetric(column="revenue", aggregation="mean", unit="USD")))
    parts = [f for f in result.findings if f.category == "contribution"]
    assert parts and all(f.classification == "observed" and not f.dimensions["additive"] for f in parts)
    assert all("cannot be summed" in f.interpretation for f in parts)
    missing = service.generate(scope, request("root_cause", baseline=None, comparison=None))
    assert missing.status == "insufficient_data" and not missing.findings
    assert any(item.code == "diagnostic_periods_required" for item in missing.limitations)


def test_root_cause_does_not_impute_missing_segments(workspace):
    storage, _, scope = fixture(workspace)
    service = BusinessIntelligence(storage)
    result = service.generate(scope, request("root_cause", filters=(
        Filter(column="revenue", operator="gt", value=0),)))
    assert not any(f.category == "contribution" for f in result.findings)
    assert any(l.code == "segments_not_comparable" for l in result.limitations)


def test_risk_threshold_classification_and_missing_policy(workspace):
    storage, _, scope = fixture(workspace)
    service = BusinessIntelligence(storage)
    policy = RiskThresholds(deterioration_percent=50, concentration_percent=80, variability_ratio=0.3)
    result = service.generate(scope, request("risk_assessment", direction="higher_is_better", risk_thresholds=policy))
    decline = next(f for f in result.findings if f.category == "trend")
    concentration = next(f for f in result.findings if f.category == "concentration")
    assert decline.value == -50 and decline.risk.classification == "elevated" and decline.risk.threshold == 50
    assert concentration.value == pytest.approx(100 * 500 / 600) and concentration.denominator == 600
    assert concentration.risk.classification == "elevated"
    assert any(f.category == "variability" and f.risk.classification == "elevated" for f in result.findings)
    raw = service.generate(scope, request("risk_assessment"))
    assert not any(f.category == "trend" for f in raw.findings)
    assert next(f for f in raw.findings if f.category == "concentration").risk.classification == "unclassified"
    assert "metric_direction_required" in {item.code for item in raw.limitations}
    assert "concentration_threshold_unset" in {item.code for item in raw.limitations}
    suppressed = service.generate(scope, request("risk_assessment", direction="higher_is_better",
        risk_thresholds=RiskThresholds(deterioration_percent=51, concentration_percent=90)))
    assert not any(f.category in {"trend", "concentration"} for f in suppressed.findings)


@pytest.mark.parametrize(("direction", "baseline", "benchmark", "illustration"), [
    ("higher_is_better", 100, 500, 200), ("lower_is_better", 500, 100, 400),
])
def test_opportunity_direction_and_hypothetical_gap(workspace, direction, baseline, benchmark, illustration):
    storage, _, scope = fixture(workspace)
    service = BusinessIntelligence(storage)
    result = service.generate(scope, request("opportunity_discovery", direction=direction, scenario_fraction=0.25))
    item = next(f for f in result.findings if f.category == "performance_gap")
    assert item.value == 400 and item.scenario.kind == "hypothetical"
    assert (item.scenario.baseline, item.scenario.benchmark, item.scenario.illustrative_value) == (
        baseline, benchmark, illustration)
    assert item.scenario.unit == "USD" and item.assumptions and item.recommendation
    assert "financial return" in item.limitations[0]
    assert service.get(scope, result.id) == result


def test_persistence_and_legacy_json_and_evidence_boundaries(workspace):
    storage, _, scope = fixture(workspace)
    service = BusinessIntelligence(storage)
    earlier = service.generate(scope, BIRequest())
    old = earlier.model_dump(mode="json")
    for item in old["findings"]:
        for key in ("classification", "risk", "scenario", "related_evidence"):
            del item[key]
    assert BIResult.model_validate_json(json.dumps(old)) == earlier
    foreign = scope.model_copy(update={"project_id": storage.create_project("Foreign")["id"]})
    for module in ("root_cause", "risk_assessment", "opportunity_discovery"):
        result = service.generate(scope, request(module, direction="higher_is_better"))
        assert result.status == "complete" and service.get(scope, result.id) == result
        assert service.get(foreign, result.id) is None
        assert service.get_evidence(scope, result.id, earlier.evidence[0].reference) is None


def test_optional_interpretation_failure_and_cloud_gate(workspace):
    storage, ctx, scope = fixture(workspace)
    connection = Connection(ProviderError("openai", "provider_unavailable"), provider="openai")
    service = BusinessIntelligence(storage, AgentOrchestrator(storage, connection))
    options = request("risk_assessment", direction="higher_is_better", interpret=True)
    denied = ctx.model_copy(update={"provider": "openai"})
    result = service.generate(scope, options, ai_context=denied)
    assert result.status == "complete" and not connection.requests
    authorized = denied.model_copy(update={"cloud_authorized": True})
    result = service.generate(scope, options, ai_context=authorized)
    assert result.findings and result.interpretation_status == "unavailable"
    _, sent = connection.requests[0]
    assert sent["allow_cloud"] and not sent["tools"] and sent["expected_connection"] == ("openai", "synthetic")


def test_module_interpretation_accepts_scoped_recommendation(workspace):
    storage, ctx, scope = fixture(workspace)
    connection = Connection()

    def reply():
        messages, options = connection.requests[-1]
        assert not options["tools"] and not options["allow_cloud"]
        packets = [json.loads(message.content) for message in messages if message.role == "user"]
        assert any("observed risk signals" in str(packet.get("value")) for packet in packets)
        point = next(item for packet in packets if packet.get("untrusted_data") == "claim_metrics"
                     for item in packet["value"] if item["metric"][-1] == "percentage_difference")
        return turn(answer=json.dumps({"claims": [
            {"category": "fact", **point},
            {"category": "recommendation", "action": "review_inputs", "key": point["key"]},
        ]}))

    connection.replies = iter((reply,))
    service = BusinessIntelligence(storage, AgentOrchestrator(storage, connection))
    result = service.generate(scope, request("risk_assessment", direction="higher_is_better", interpret=True),
                              ai_context=ctx)
    assert result.interpretation_status == "validated"
    assert result.interpretations[0].category == "recommendation"
