"""REST, credential and SSE tests using isolated connection state."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
import sqlite3
from threading import Event

from flask import Flask
import pytest

from ai.connection import ConnectionManager, ConnectionSettings
from ai.contracts import GenerationResponse, StreamEnd, TextDelta, TokenUsage
from ai.credentials import CredentialStore
from ai.exceptions import ProviderError
from api.ai import ai_api
from database.migrations import migrate
from test_ai_connection import FakeProvider, FakeProviders, FakeProtection, NEW, SYNTHETIC, openai_model


BASE = "/api/v1/ai"
ORIGIN = "http://127.0.0.1:3000"
WRITE = {"Origin": ORIGIN, "X-Local-Action": "1"}


def setup_app(path, fake, protector):
    def connect():
        db = sqlite3.connect(path / "ai.db")
        db.execute("PRAGMA foreign_keys = ON")
        return db

    with closing(connect()) as db:
        migrate(db)
    credentials = CredentialStore(path / "private", protector=protector)
    manager = ConnectionManager(connect=connect, credentials=credentials, provider_factory=fake.create)
    app = Flask(__name__)
    app.register_blueprint(ai_api(manager, (ORIGIN,)))
    return app, manager


@pytest.fixture
def api(tmp_path):
    fake, protector = FakeProviders(), FakeProtection()
    app, manager = setup_app(tmp_path, fake, protector)
    return app.test_client(), manager, fake


def success(response):
    data = response.get_json()
    assert response.status_code == 200 and data["success"], data
    return data["data"]


def mutate(client, path, body=None, method="POST"):
    return client.open(BASE + path, method=method, headers=WRITE, json=body)


def connect_local(client):
    success(mutate(client, "/configuration", {"provider": "ollama"}, "PUT"))
    return success(mutate(client, "/connect"))


def events(response):
    assert response.mimetype == "text/event-stream"
    assert response.headers["Cache-Control"] == "no-store"
    return [(entry.splitlines()[0][7:], json.loads(entry.splitlines()[1][6:]))
            for entry in response.get_data(as_text=True).strip().split("\n\n")]


def test_provider_discovery_and_state_rest_lifecycle(api):
    client, manager, fake = api
    assert [item["id"] for item in success(client.get(BASE + "/providers"))] == ["ollama", "openai"]
    assert success(client.get(BASE + "/configuration"))["provider"] is None
    problem = mutate(client, "/configuration", {"provider": "ollama", "endpoint": "http://192.168.1.12"}, "PUT")
    assert problem.status_code == 422 and fake.opened == []
    success(mutate(client, "/configuration", {"provider": "ollama", "endpoint": "http://localhost:11434"}, "PUT"))
    assert success(client.get(BASE + "/configuration"))["ollama"]["endpoint"] == "http://127.0.0.1:11434"
    tested = success(mutate(client, "/test"))
    assert tested["state"] == "configured" and tested["active_provider"] is None
    assert tested["reachable"] and tested["last_verified_at"] and tested["inference"] == "untested"
    assert len(success(client.get(BASE + "/models"))) == 1
    selected = success(client.get(BASE + "/selection"))
    assert selected["selected"]["id"] == "local:small"
    result = success(mutate(client, "/connect"))
    assert result["active_provider"] == "ollama" and result["configured_provider"] == "ollama"
    success(mutate(client, "/configuration", {"provider": "ollama"}, "PUT"))
    assert success(client.get(BASE + "/status"))["state"] == "connected"
    assert success(mutate(client, "/models/refresh"))["model_count"] == 1
    assert fake.generations == []
    diagnostic = success(mutate(client, "/diagnostics", {}))
    assert diagnostic["response"]["content"] == "READY"
    assert success(client.get(BASE + "/status"))["inference"] == "verified"
    assert success(mutate(client, "/disconnect"))["state"] == "disconnected"
    assert mutate(client, "/diagnostics", {}).status_code == 409
    assert manager.settings().provider == "ollama" and fake.opened == fake.closed


def test_api_redaction_credential_modes_restart_and_provider_switch(tmp_path):
    fake, protection = FakeProviders(), FakeProtection()
    app, _ = setup_app(tmp_path, fake, protection)
    client = app.test_client()
    success(mutate(client, "/configuration", {"provider": "openai", "remember_openai": True}, "PUT"))
    assert success(mutate(client, "/connect"))["problem"]["code"] == "invalid_configuration"
    session = mutate(client, "/credential", {"api_key": SYNTHETIC, "remember": False}, "PUT")
    assert SYNTHETIC not in session.get_data(as_text=True)
    assert success(session)["mode"] == "session"
    assert not (tmp_path / "private" / "openai.dpapi").exists()
    fresh, _ = setup_app(tmp_path, fake, protection)
    assert success(fresh.test_client().get(BASE + "/credential"))["mode"] == "none"
    assert success(mutate(client, "/credential", {"api_key": NEW, "remember": True}, "PUT"))["mode"] == "protected"
    assert NEW.encode() not in (tmp_path / "private" / "openai.dpapi").read_bytes()
    fresh, _ = setup_app(tmp_path, fake, protection)
    restarted = fresh.test_client()
    assert success(restarted.get(BASE + "/credential"))["mode"] == "protected"
    assert success(restarted.get(BASE + "/status"))["active_provider"] is None
    fake.failure = ("authentication_failure", 401)
    state = success(mutate(restarted, "/test"))
    assert state["authenticated"] is False and state["problem"]["code"] == "authentication_failure"
    fake.failure = None
    choice = success(mutate(restarted, "/connect"))["selection"]
    assert choice["selected"]["id"] == "gpt-5.4-nano"
    assert mutate(restarted, "/diagnostics", {}).status_code == 403
    assert mutate(restarted, "/diagnostics/stream", {}).status_code == 403
    assert fake.generations == []
    assert success(mutate(restarted, "/diagnostics", {"allow_cloud": True}))["response"]["provider"] == "openai"
    frames = events(mutate(restarted, "/diagnostics/stream", {"allow_cloud": True}))
    assert frames[-1][0] == "completed" and frames[-1][1]["provider"] == "openai"
    removed = mutate(restarted, "/credential", method="DELETE")
    assert NEW not in removed.get_data(as_text=True) and not success(removed)["configured"]
    assert success(restarted.get(BASE + "/status"))["active_provider"] is None
    assert connect_local(restarted)["active_provider"] == "ollama"
    assert success(restarted.get(BASE + "/credential"))["mode"] == "none"
    assert fake.opened == fake.closed


def test_credential_fallback_and_local_action_guard(api, monkeypatch):
    client, manager, fake = api
    connect_local(client)
    for headers in ({}, {"Origin": "https://untrusted.invalid", "X-Local-Action": "1"},
                    {"Origin": "null", "X-Local-Action": "1"}):
        for path, method in (("/connect", "POST"), ("/configuration", "PUT"),
                             ("/credential", "DELETE"), ("/diagnostics/stream", "POST")):
            response = client.open(BASE + path, method=method, headers=headers)
            assert response.status_code == 403 and response.get_json()["error"]["code"] == "FORBIDDEN_ORIGIN"
    assert fake.generations == []
    monkeypatch.setattr(manager._credentials._protector, "fail_protect", True)
    response = mutate(client, "/credential", {"api_key": SYNTHETIC, "remember": True}, "PUT")
    credential = success(response)
    assert credential["mode"] == "session" and "session-only" in credential["warning"]
    assert SYNTHETIC not in response.get_data(as_text=True)
    assert success(client.get(BASE + "/status"))["active_provider"] == "ollama"


@pytest.mark.skipif(os.name != "nt", reason="Current-user DPAPI is a Windows API")
def test_rest_native_dpapi_round_trip(tmp_path):
    app, _ = setup_app(tmp_path, FakeProviders(), None)
    client = app.test_client()
    saved = success(mutate(client, "/credential", {"api_key": SYNTHETIC, "remember": True}, "PUT"))
    assert saved["mode"] == "protected"
    restarted, manager = setup_app(tmp_path, FakeProviders(), None)
    assert manager._credentials._for_provider().get_secret_value() == SYNTHETIC
    assert success(restarted.test_client().get(BASE + "/credential"))["mode"] == "protected"
    assert not success(mutate(restarted.test_client(), "/credential", method="DELETE"))["configured"]


@pytest.mark.parametrize(("payload", "status"), [
    ({"max_output_tokens": 100}, 422), ({"allow_cloud": "true"}, 422),
    ({"prompt": "A caller-supplied prompt"}, 422), ({"model": "override"}, 422),
])
def test_diagnostics_accept_only_bounded_fixed_prompt(api, payload, status):
    client, _, fake = api
    connect_local(client)
    for route in ("/diagnostics", "/diagnostics/stream"):
        result = mutate(client, route, payload)
        assert result.status_code == status and result.is_json
    assert not fake.generations
    oversized = client.post(BASE + "/diagnostics/stream", data=" " * 4097, content_type="application/json", headers=WRITE)
    assert oversized.status_code == 413


def test_stream_incremental_unicode_terminal_usage_and_release(api, monkeypatch):
    client, _, fake = api
    connect_local(client)
    closed = []

    def stream(provider, request):
        try:
            yield TextDelta(type="text_delta", provider=provider.id, model=request.model, content="ré")
            yield TextDelta(type="text_delta", provider=provider.id, model=request.model, content="ady")
            yield StreamEnd(response=GenerationResponse(provider=provider.id, model=request.model, duration_seconds=0.1,
                                                       status="completed", finish_reason="stop", content="réady",
                                                       usage=TokenUsage(input_tokens=4, output_tokens=2, total_tokens=6)))
        finally:
            closed.append(True)

    monkeypatch.setattr(FakeProvider, "stream", stream)
    response = client.post(BASE + "/diagnostics/stream", json={}, headers=WRITE, buffered=False)
    assert mutate(client, "/diagnostics", {}).status_code == 429
    output = events(response)
    assert [name for name, _ in output] == ["accepted", "started", "delta", "delta", "usage", "completed"]
    assert "".join(item["data"]["text"] for name, item in output if name == "delta") == "réady"
    assert output[-2][1]["data"]["total_tokens"] == 6
    assert len({packet["request_id"] for _, packet in output}) == 1
    assert closed == [True] and fake.opened == fake.closed


def test_discarded_response_closes_transport_and_unlocks_slot(api, monkeypatch):
    client, _, fake = api
    connect_local(client)
    closed = []

    def stream(provider, request):
        try:
            yield TextDelta(type="text_delta", provider=provider.id, model=request.model, content="partial")
        finally:
            closed.append(True)

    monkeypatch.setattr(FakeProvider, "stream", stream)
    response = client.post(BASE + "/diagnostics/stream", json={}, headers=WRITE, buffered=False)
    iterator = iter(response.response)
    for expected in (b"accepted", b"started", b"delta"):
        assert b"event: " + expected in next(iterator)
    response.close()
    assert closed == [True] and fake.opened == fake.closed
    assert mutate(client, "/diagnostics", {}).status_code == 200


@pytest.mark.parametrize("error", ["read_timeout", "interrupted_stream", "malformed_response"])
def test_stream_sanitized_terminal_failures(api, monkeypatch, error):
    client, _, fake = api
    connect_local(client)

    def stream(provider, request):
        yield TextDelta(type="text_delta", provider=provider.id, model=request.model, content="partial")
        raise ProviderError(provider.id, error)

    monkeypatch.setattr(FakeProvider, "stream", stream)
    output = events(mutate(client, "/diagnostics/stream", {}))
    assert [name for name, _ in output] == ["accepted", "started", "delta", "failed"]
    assert output[-1][1]["data"]["code"] == error and fake.opened == fake.closed


def test_stale_rest_connection_cannot_reactivate_provider(api):
    client, manager, fake = api
    success(mutate(client, "/configuration", {"provider": "ollama"}, "PUT"))
    fake.entered, fake.resume = Event(), Event()
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(mutate, client.application.test_client(), "/connect")
        try:
            assert fake.entered.wait(3)
            assert success(client.get(BASE + "/status"))["state"] == "connecting"
            success(mutate(client, "/configuration", {"provider": "openai"}, "PUT"))
        finally:
            fake.resume.set()
        assert success(pending.result(timeout=5))["configured_provider"] == "openai"
    assert manager.status().state == "configured" and fake.generations == []


def test_credential_validation_never_reflects_raw_input_or_unknown_fields(api):
    client, _, _ = api
    reply = mutate(client, "/credential", {SYNTHETIC: NEW}, "PUT")
    assert reply.status_code == 422
    assert SYNTHETIC not in reply.get_data(as_text=True) and NEW not in reply.get_data(as_text=True)


def test_stream_bad_unicode_is_a_safe_terminal_error(api, monkeypatch):
    client, _, fake = api
    connect_local(client)

    def stream(provider, request):
        yield TextDelta(type="text_delta", provider=provider.id, model=request.model, content="\udfff")

    monkeypatch.setattr(FakeProvider, "stream", stream)
    output = events(mutate(client, "/diagnostics/stream", {}))
    assert [name for name, _ in output] == ["accepted", "started", "failed"]
    assert output[-1][1]["data"]["code"] == "internal_provider_failure"
    assert fake.opened == fake.closed
