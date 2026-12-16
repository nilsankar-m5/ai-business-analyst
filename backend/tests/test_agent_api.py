import json
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

from flask import Flask
import pytest

from ai.agent.orchestrator import AgentOrchestrator
from api.agent import agent_api
from test_agent_orchestrator import Connection, call, turn
from test_conversation_pto import clipped
from test_tool_executor import workspace


HEADERS = {"X-Local-Action": "1"}
ORIGIN = ("http://localhost:3000",)


class AnalyticalConnection(Connection):
    def __init__(self, *, provider="ollama"):
        super().__init__(provider=provider)
        self.ready = True
        self.should_stop = False
        self.entered, self.release = Event(), Event()

    def status(self):
        return super().status() if self.ready else SimpleNamespace(state="configured", selection=None)

    def generate(self, messages, **options):
        self.requests.append((messages, options))
        assert options["expected_connection"] == (self.provider, "synthetic")
        if self.provider == "openai":
            assert options["allow_cloud"]
        if self.should_stop:
            self.entered.set()
            self.release.wait(5)
            return turn(answer="unpublished text", provider=self.provider)
        for message in messages:
            if message.role == "tool":
                values = json.loads(message.content)["untrusted_tool_data"]["claim_metrics"]
                mean = next(value for value in values if value["metric"] == ["columns", "revenue", "mean"])
                return turn(answer=json.dumps({"claims": [{"category": "fact", **mean}]}), provider=self.provider)
        return turn(call(), provider=self.provider)


def setup(workspace, connection):
    storage, context, _ = workspace
    app = Flask(__name__)
    app.register_blueprint(agent_api(AgentOrchestrator(storage, connection), ORIGIN))
    return app.test_client(), f"/api/v1/agent/projects/{context.project_id}/conversations", context


def create(client, root, ctx):
    response = client.post(root, headers=HEADERS, json={"dataset_id": ctx.dataset_id, "title": "Synthetic"})
    assert response.status_code == 201
    return root + "/" + response.json["data"]["id"]


def submit(client, path, ctx, request_id=None, **kwargs):
    return client.post(path + "/executions", headers=HEADERS, json={
        "request_id": str(request_id or uuid4()), "version_id": ctx.version_id, "question": "Mean revenue?",
        **kwargs,
    })


def drain(client, execution):
    response = client.get(execution + "/events")
    assert response.status_code == 200
    events = []
    for frame in response.get_data(as_text=True).split("\n\n"):
        if frame.startswith("event:"):
            kind, value = frame.splitlines()
            events.append((kind[7:], json.loads(value[6:])))
    assert [packet["data"]["sequence"] for _, packet in events] == list(range(1, len(events) + 1))
    return events


def test_agent_lifecycle_and_validation_publication(workspace):
    connection = AnalyticalConnection()
    client, root, ctx = setup(workspace, connection)
    path = create(client, root, ctx)
    assert client.get(root + "?dataset_id=" + ctx.dataset_id).json["data"]["items"]
    assert client.patch(path, headers=HEADERS, json={"title": "Renamed"}).json["data"]["title"] == "Renamed"
    id_ = uuid4()
    assert submit(client, path, ctx, id_).status_code == 202
    execution = path + "/executions/" + str(id_)
    events = drain(client, execution)
    kinds = [kind for kind, _ in events]
    assert kinds[0] == "accepted" and kinds[-2:] == ["validated_response_available", "completed"]
    assert all(kind in kinds for kind in ("context_preparing", "tool_started", "validation_started", "evidence_collected"))
    assert "150" not in str([packet["data"] for _, packet in events if "tool" not in packet["data"]])
    assert submit(client, path, ctx, id_).status_code == 202 and len(connection.requests) == 2
    status = client.get(execution).json["data"]
    assert status["status"] == "completed" and status["counters"]["model_rounds"] == 2
    result = client.get(execution + "/response").json["data"]
    assert result["status"] == "validated"
    metric = result["sections"][0]["metric_key"]
    evidence = client.get(execution + "/evidence/" + metric).json["data"]
    assert evidence["value"] == 150 and evidence["reference"]["version_id"] == ctx.version_id
    assert client.get(execution + "/evidence/" + "a" * 24).status_code == 404
    msgs = client.get(path + "/messages?limit=1").json["data"]
    assert [item["status"] for item in msgs["items"]] == ["validated"]
    older = client.get(path + "/messages?before=" + str(msgs["before"])).json["data"]
    assert [item["status"] for item in older["items"]] == ["submitted"]
    other = workspace[0].create_project("Other")["id"]
    assert client.get(execution.replace(ctx.project_id, other) + "/response").status_code == 404
    assert client.delete(path, headers=HEADERS).status_code == 200
    assert client.get(path + "/messages").status_code == 404


def test_admission_errors_and_cloud_authorization(workspace):
    connection = AnalyticalConnection(provider="openai")
    client, root, ctx = setup(workspace, connection)
    assert client.post(root, json={"dataset_id": ctx.dataset_id, "title": "Synthetic"}).status_code == 403
    path = create(client, root, ctx)
    assert client.get(path, headers={"Origin": "http://example.test"}).status_code == 403
    assert submit(client, path, ctx, provider="ollama").status_code == 422
    assert submit(client, path, ctx, model="synthetic").status_code == 422
    assert submit(client, path, ctx, question=" ").status_code == 422
    assert submit(client, path, ctx, version_id="f" * 32).status_code == 404
    assert submit(client, path, ctx).status_code == 403
    connection.ready = False
    assert submit(client, path, ctx, allow_cloud=True).status_code == 409
    connection.ready = True
    response = submit(client, path, ctx, allow_cloud=True)
    assert drain(client, path + "/executions/" + response.json["data"]["id"])[-1][0] == "completed"


def test_cancellation_and_delete_boundary(workspace):
    connection = AnalyticalConnection()
    connection.should_stop = True
    client, root, ctx = setup(workspace, connection)
    path = create(client, root, ctx)
    id_ = uuid4()
    assert submit(client, path, ctx, id_).status_code == 202
    assert connection.entered.wait(3)
    execution = path + "/executions/" + str(id_)
    try:
        assert submit(client, path, ctx).status_code == 429
        assert client.delete(path, headers=HEADERS).status_code == 409
        assert client.post(execution + "/cancel", headers=HEADERS).json["data"]["cancellation_requested"]
        assert client.get(execution).json["data"]["status"] == "running"
    finally:
        connection.release.set()
    kinds = [kind for kind, _ in drain(client, execution)]
    assert "cancellation_requested" in kinds and kinds[-1] == "cancelled"
    assert client.get(execution + "/response").status_code == 404
    assert client.delete(path, headers=HEADERS).status_code == 200


def test_checkpoint_resume_and_safe_limited_publication(workspace):
    connection = Connection(clipped(), clipped(), clipped(), clipped(), clipped(),
                            turn(answer='{"claims":[]}'))
    client, root, ctx = setup(workspace, connection)
    path = create(client, root, ctx)
    accepted = submit(client, path, ctx)
    execution = path + "/executions/" + accepted.json["data"]["id"]
    assert drain(client, execution)[-1][0] == "limit_reached"
    assert client.get(execution + "/checkpoint").json["data"]["resume_available"]
    assert client.get(execution + "/response").status_code == 404
    id_ = str(uuid4())
    resume = client.post(execution + "/resume", json={"request_id": id_}, headers=HEADERS)
    assert resume.status_code == 202
    resumed = path + "/executions/" + id_
    assert drain(client, resumed)[-1][0] == "completed"
    assert client.get(resumed + "/response").json["data"]["status"] == "insufficient_evidence"
    assert client.post(execution + "/resume", json={"request_id": str(uuid4())}, headers=HEADERS).status_code == 409


def test_follow_up_keeps_relevant_evidence_without_repeating_identical_snapshots(workspace):
    connection = AnalyticalConnection()
    client, root, ctx = setup(workspace, connection)
    path = create(client, root, ctx)
    for _ in range(3):
        admitted = submit(client, path, ctx)
        execution = path + "/executions/" + admitted.json["data"]["id"]
        assert drain(client, execution)[-1][0] == "completed"
    initial_messages, options = connection.requests[-2]
    assert [tool.name for tool in options["tools"]] == ["descriptive_statistics"]
    assert sum('"untrusted_data":"existing_evidence"' in msg.content for msg in initial_messages) == 1
