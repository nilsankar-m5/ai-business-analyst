from hashlib import sha256
from urllib.parse import urlencode
from uuid import uuid4

from flask import Flask
import pytest

from ai.agent.orchestrator import AgentOrchestrator
from ai.exceptions import ProviderError
from analytics.business_intelligence import BusinessIntelligence
from api.agent_jobs import AgentJobs
from api.business_intelligence import bi_api
from test_agent_orchestrator import Connection, turn
from test_bi_modules import request
from test_business_intelligence import fixture, mocked_interpretation
from test_tool_executor import SOURCE, workspace


ROOT = "/api/v1/bi"
HEADERS = {"X-Local-Action": "1"}


def setup(workspace, managed):
    storage, _, scope = fixture(workspace)
    app = Flask(__name__)
    jobs = AgentJobs()
    app.register_blueprint(bi_api(BusinessIntelligence(storage, AgentOrchestrator(storage, managed)), managed, jobs,
                                  ("http://localhost:3000",)))
    return app.test_client(), scope, jobs


def read(client, endpoint, scope, **extra):
    return client.get(ROOT + endpoint + "?" + urlencode({**scope.model_dump(), **extra}))


def run(client, scope, module, **options):
    body = request(module, **options).model_dump(mode="json")
    return client.post(ROOT + "/results?" + urlencode(scope.model_dump()), json=body, headers=HEADERS)


@pytest.mark.parametrize("module", ["insights", "root_cause", "risk_assessment", "opportunity_discovery"])
def test_real_endpoints_round_trip(workspace, module):
    client, scope, _ = setup(workspace, Connection())
    cap = client.get(ROOT + "/capabilities").json["data"]
    assert {row["id"] for row in cap["modules"]} == {"insights", "root_cause", "risk_assessment", "opportunity_discovery"}
    result = run(client, scope, module, direction="higher_is_better", scenario_fraction=0.5)
    assert result.status_code == 201
    data = result.json["data"]
    assert data["status"] == "complete" and data["module"] == module
    route = "/results/" + data["id"]
    assert read(client, route, scope).json["data"] == data
    ref = data["findings"][0]["evidence"]
    detail = read(client, route + "/evidence/" + ref["evidence_id"], scope)
    assert detail.status_code == 200 and detail.json["data"]["calculation"]["version_sha256"] == sha256(SOURCE).hexdigest()
    assert read(client, route + "/evidence/" + str(uuid4()), scope).status_code == 404
    listed = read(client, "/results", scope, module=module, limit=1).json["data"]
    assert len(listed["items"]) == 1 and listed["items"][0]["id"] == data["id"]


def test_isolation_validation_empty_data_and_integrity(workspace):
    storage, _, scope = fixture(workspace)
    client, _, _ = setup(workspace, Connection())
    data = run(client, scope, "insights").json["data"]
    route = "/results/" + data["id"]
    alternate = storage.save_version(scope.project_id, scope.dataset_id, scope.version_id,
                                     storage.load_frame(scope.project_id, scope.dataset_id, scope.version_id))
    for other in (scope.model_copy(update={"version_id": alternate["id"]}),
                  scope.model_copy(update={"project_id": storage.create_project("Other synthetic")["id"]})):
        assert read(client, route, other).status_code == 404
        assert read(client, route + "/evidence/" + data["evidence"][0]["reference"]["evidence_id"], other).status_code == 404
    assert client.get(ROOT + "/capabilities", headers={"Origin": "https://example.test"}).status_code == 403
    url = ROOT + "/results?" + urlencode(scope.model_dump())
    assert client.post(url, json={}, headers={}).status_code == 403
    assert client.post(url, json={"provider": "openai"}, headers=HEADERS).status_code == 422
    assert client.post(url, json={"group_column": []}, headers=HEADERS).status_code == 422
    empty = client.post(url, json={"module": "root_cause", "filters": [
        {"column": "region", "operator": "equals", "value": "impossible"},
    ]}, headers=HEADERS)
    assert empty.json["data"]["status"] == "insufficient_data"
    bad = client.post(url, json={"metrics": [{"kind": "aggregate", "column": "missing", "aggregation": "sum"}]},
                      headers=HEADERS).json["data"]
    assert any(item["code"] == "metric_column_unavailable" for item in bad["limitations"])
    with storage.open_source(scope.project_id, scope.dataset_id) as file:
        assert file.read() == SOURCE


@pytest.mark.parametrize(("direction", "target"), [("higher_is_better", 200), ("lower_is_better", 400)])
def test_opportunity_scenarios_and_risk_thresholds(workspace, direction, target):
    client, scope, _ = setup(workspace, Connection())
    result = run(client, scope, "opportunity_discovery", direction=direction, scenario_fraction=0.25).json["data"]
    assert next(item["scenario"]["illustrative_value"] for item in result["findings"] if item.get("scenario")) == target
    url = ROOT + "/results?" + urlencode(scope.model_dump())
    body = request("risk_assessment", direction="higher_is_better").model_dump(mode="json")
    body["risk_thresholds"] = {"deterioration_percent": 50}
    risk = client.post(url, json=body, headers=HEADERS).json["data"]
    assert any(item["risk"]["classification"] == "elevated" for item in risk["findings"] if item.get("risk"))
    assert any(item["risk"]["classification"] == "unclassified" for item in risk["findings"] if item.get("risk"))


def test_cloud_gate_shared_admission_and_deterministic_fallback(workspace):
    managed = Connection(ProviderError("openai", "provider_unavailable"), provider="openai")
    client, scope, jobs = setup(workspace, managed)
    url = ROOT + "/results?" + urlencode(scope.model_dump())
    candidate = {"interpret": True}
    assert client.post(url, json=candidate, headers=HEADERS).status_code == 403
    candidate["allow_cloud"] = True
    with jobs.reserve() as admitted:
        assert admitted and client.post(url, json=candidate, headers=HEADERS).status_code == 429
    data = client.post(url, json=candidate, headers=HEADERS).json["data"]
    assert data["status"] == "complete" and data["interpretation_status"] == "unavailable"
    assert "provider_unavailable" not in str(data)
    assert len(managed.requests) == 1 and managed.requests[0][1]["allow_cloud"]


def test_mocked_validated_interpretation_through_api(workspace):
    managed = Connection()
    managed.replies = iter([lambda: mocked_interpretation(managed), turn(answer='{"claims":[]}')])
    client, scope, _ = setup(workspace, managed)
    response = client.post(ROOT + "/results?" + urlencode(scope.model_dump()), headers=HEADERS, json={
        "interpret": True, "objective": "Review mean revenue", "metrics": [
            {"kind": "aggregate", "column": "revenue", "aggregation": "mean"},
        ],
    })
    data = response.json["data"]
    assert response.status_code == 201 and data["interpretation_status"] == "validated"
    assert [item["category"] for item in data["interpretations"]] == ["recommendation"]
