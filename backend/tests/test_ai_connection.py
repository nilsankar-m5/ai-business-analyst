"""Selection, safe settings, credential persistence and lifecycle verification."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import itertools
import json
import os
from pathlib import Path
import sqlite3
from threading import Event

from pydantic import SecretStr, ValidationError
import pytest

from ai.connection import CloudAuthorizationRequired, ConnectionError, ConnectionManager, ConnectionSettings
from ai.contracts import GenerationResponse, Message, ModelCapabilities, ModelMetadata, OllamaConfig, StreamEnd
from ai.credentials import CredentialError, CredentialStore, WindowsDPAPI
from ai.exceptions import ProviderError
from ai.model_selection import Requirements, select_model
from database.migrations import migrate


SYNTHETIC = "synthetic-test-credential"
NEW = "synthetic-replacement-credential"
MESSAGES = (Message(role="user", content="Reply READY."),)
SMALL = "local:small"
NANO = "gpt-5.4-nano"
MINI = "gpt-5.4-mini"


def model(id=SMALL, *, provider="ollama", size="3.2B", loaded=None, text="supported", **capabilities):
    return ModelMetadata(
        id=id, provider=provider, deployment="local" if provider == "ollama" else "remote",
        parameter_size=size, loaded=loaded,
        capabilities=ModelCapabilities(text_generation=text, conversational=text, **capabilities),
    )


def openai_model(id):
    return model(id, provider="openai", text="unknown")


def test_deterministic_local_ranking_without_hardware_guesses():
    candidates = (
        model("large", size="12B", loaded=True, context_window=32000),
        model("embedding", size="125M", text="unsupported"),
        model("text:small", size="1B"),
        model("text:loaded", size="4B", loaded=True),
        model("text:unknown", size=None, loaded=True),
        model("text:remote", size="1B").model_copy(update={"deployment": "remote"}),
    )
    expected = select_model("ollama", candidates)
    assert expected.selected.id == "text:loaded"
    for ordering in itertools.permutations(candidates):
        assert select_model("ollama", ordering) == expected
    assert expected.alternatives == ("text:small", "text:unknown", "large")
    assert expected.unknown_capabilities == ("streaming", "structured_output", "tool_calling")
    assert any("GPU" in detail for detail in expected.resources)


@pytest.mark.parametrize("requirements", [
    Requirements(streaming=True), Requirements(structured_output=True), Requirements(tool_calling=True),
    Requirements(min_context=1), Requirements(min_output=10),
])
def test_unknown_capabilities_and_limits_cannot_qualify(requirements):
    result = select_model("ollama", (model(),), requirements)
    assert result.status == "unavailable" and result.selected is None


def test_requirements_override_and_unavailable_catalogues():
    compatible = model(streaming="supported", structured_output="supported", tool_calling="supported",
                       context_window=8_000, max_output_tokens=256)
    requirements = Requirements(streaming=True, structured_output=True, tool_calling=True, min_context=4_000, min_output=64)
    assert select_model("ollama", (compatible,), requirements, override=SMALL).selected == compatible
    assert select_model("ollama", (compatible,), requirements, override="missing").alternatives == (SMALL,)
    assert select_model("ollama", (), requirements).status == "unavailable"
    assert select_model("ollama", (openai_model(NANO),)).status == "unavailable"
    assert select_model("ollama", (model(text="unsupported"),)).status == "unavailable"


def test_openai_exact_documented_compatibility_and_preferences():
    catalogue = tuple(map(openai_model, ("unlisted-family", "gpt-5.4-nano-unreviewed", MINI, NANO)))
    result = select_model("openai", catalogue, Requirements(tool_calling=True, min_context=100_000))
    assert result.selected.id == NANO and result.capability_source == "documented_compatibility"
    assert result.selected.capabilities.max_output_tokens == 128_000
    assert select_model("openai", catalogue, preferences=(MINI,)).selected.id == MINI
    assert select_model("openai", catalogue[:2]).status == "unavailable"
    denied = catalogue[-1].model_copy(update={"capabilities": ModelCapabilities(text_generation="unsupported")})
    assert select_model("openai", (denied,)).status == "unavailable"


class FakeProtection:
    """Test double only. No plaintext credential is written by these tests."""

    def __init__(self):
        self.secrets = {}
        self.fail_protect = self.fail_read = False

    def protect(self, value):
        if self.fail_protect:
            raise CredentialError("synthetic encryption failure")
        blob = b"opaque-test-record-" + str(len(self.secrets)).encode()
        self.secrets[blob] = value
        return blob

    def unprotect(self, blob):
        if self.fail_read or blob not in self.secrets:
            raise CredentialError("synthetic decryption failure")
        return self.secrets[blob]


def test_session_and_explicit_environment_precedence(tmp_path):
    store = CredentialStore(tmp_path, protector=FakeProtection(), environment_key=SecretStr(NEW))
    assert store.status().mode == "environment"
    assert store.set(SYNTHETIC).mode == "session"
    assert store._for_provider().get_secret_value() == SYNTHETIC
    assert not list(tmp_path.iterdir())
    assert store.clear_session().mode == "environment"
    assert not store.remove().configured
    assert NEW not in store.status().model_dump_json()
    assert CredentialStore(tmp_path, environment_key=NEW).status().mode == "environment"


def test_replacement_restart_removal_and_corruption(tmp_path):
    protector = FakeProtection()
    store = CredentialStore(tmp_path, protector=protector, environment_key=NEW)
    saved = store.set(SYNTHETIC, remember=True)
    assert saved.mode == "protected" and SYNTHETIC not in saved.model_dump_json()
    path = tmp_path / "openai.dpapi"
    assert SYNTHETIC.encode() not in path.read_bytes()
    assert store._for_provider().get_secret_value() == SYNTHETIC
    assert store.set(NEW, remember=True).mode == "protected"
    assert CredentialStore(tmp_path, protector=protector)._for_provider().get_secret_value() == NEW
    path.write_bytes(b"broken test data")
    restarted = CredentialStore(tmp_path, protector=protector)
    assert not restarted.status().configured and "Re-enter" in restarted.status().warning
    assert restarted.set(SYNTHETIC).mode == "session" and not path.exists()
    assert restarted.remove().mode == "none"


def test_atomic_replacement_failure_keeps_previous_valid_file(tmp_path, monkeypatch):
    protector = FakeProtection()
    store = CredentialStore(tmp_path, protector=protector)
    store.set(SYNTHETIC, remember=True)
    before = (tmp_path / "openai.dpapi").read_bytes()

    def failing_replace(*_):
        raise PermissionError("synthetic failure")

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", failing_replace)
        fallback = store.set(NEW, remember=True)
    assert fallback.mode == "session" and "restart" in fallback.warning
    assert store._for_provider().get_secret_value() == NEW
    assert (tmp_path / "openai.dpapi").read_bytes() == before
    assert list(tmp_path.iterdir()) == [tmp_path / "openai.dpapi"]
    assert CredentialStore(tmp_path, protector=protector)._for_provider().get_secret_value() == SYNTHETIC


def test_encryption_and_decryption_failure_fallback(tmp_path):
    protector = FakeProtection()
    store = CredentialStore(tmp_path, protector=protector)
    protector.fail_protect = True
    assert store.set(SYNTHETIC, remember=True).mode == "session"
    assert not list(tmp_path.iterdir())
    protector.fail_protect = False
    assert store.set(SYNTHETIC, remember=True).mode == "protected"
    protector.fail_read = True
    assert "Re-enter" in store.status().warning
    assert store.set(NEW, remember=False).mode == "session"
    assert not list(tmp_path.iterdir())
    with pytest.raises(CredentialError) as error:
        store.set("invalid key with spaces")
    assert "invalid key with spaces" not in str(error.value)


def test_unsupported_os_never_persists_plaintext(tmp_path, monkeypatch):
    class UnsupportedProtection:
        def protect(self, data):
            with monkeypatch.context() as patch:
                patch.setattr(os, "name", "posix")
                return WindowsDPAPI().protect(data)

    store = CredentialStore(tmp_path, protector=UnsupportedProtection())
    assert store.set(SYNTHETIC, remember=True).mode == "session"
    assert not list(tmp_path.iterdir())


@pytest.mark.skipif(os.name != "nt", reason="Current-user DPAPI is a Windows API")
def test_windows_native_dpapi_roundtrip(tmp_path):
    store = CredentialStore(tmp_path)
    assert store.set(SYNTHETIC, remember=True).mode == "protected"
    cipher = (tmp_path / "openai.dpapi").read_bytes()
    assert cipher != SYNTHETIC.encode() and SYNTHETIC.encode() not in cipher
    assert CredentialStore(tmp_path)._for_provider().get_secret_value() == SYNTHETIC
    assert store.remove().configured is False


class FakeProviders:
    def __init__(self):
        self.catalogues = {"ollama": (model(streaming="supported"),), "openai": (openai_model(NANO),)}
        self.opened = []
        self.closed = []
        self.generations = []
        self.failure = None
        self.generation_failure = None
        self.entered = self.resume = None

    def create(self, settings, credential):
        return FakeProvider(self, settings.provider, credential)


class FakeProvider:
    def __init__(self, fixture, id, credential):
        self.fixture = fixture
        self.id = id
        self.credential = credential

    def __enter__(self):
        self.fixture.opened.append(self.id)
        if self.id == "ollama":
            assert self.credential is None
        else:
            assert isinstance(self.credential, SecretStr)
        return self

    def __exit__(self, *_):
        self.fixture.closed.append(self.id)

    def catalogue(self):
        if self.fixture.entered:
            entered, resume = self.fixture.entered, self.fixture.resume
            entered.set()
            assert resume.wait(5)
        if self.fixture.failure:
            raise ProviderError(self.id, *self.fixture.failure)
        return self.fixture.catalogues[self.id]

    def generate(self, request):
        self.fixture.generations.append((self.id, request.model))
        if self.fixture.generation_failure:
            raise ProviderError(self.id, self.fixture.generation_failure)
        return GenerationResponse(provider=self.id, model=request.model, content="READY", status="completed",
                                  finish_reason="stop", duration_seconds=0.1)

    def stream(self, request):
        yield StreamEnd(response=self.generate(request))


@pytest.fixture
def setup(tmp_path):
    def connect():
        db = sqlite3.connect(tmp_path / "settings.db")
        db.execute("PRAGMA foreign_keys = ON")
        return db

    with closing(connect()) as db:
        migrate(db)
    fake = FakeProviders()
    protector = FakeProtection()
    def build():
        return ConnectionManager(connect=connect, credentials=CredentialStore(tmp_path / "credentials", protector=protector),
                                 provider_factory=fake.create)
    return build, fake, connect


def test_connection_lifecycle_and_restart_settings_are_safe(setup):
    build, fake, db_connect = setup
    manager = build()
    assert manager.status().state == "disconnected"
    with pytest.raises(ConnectionError):
        manager.connect()
    with pytest.raises(ValidationError):
        OllamaConfig(endpoint="http://example.test")
    settings = ConnectionSettings(provider="ollama", ollama_preferences=(SMALL,))
    manager.configure(settings)
    assert build().status().state == "disconnected"
    manager.save_configuration()
    assert manager.test_connection().state == "configured"
    connected = manager.connect()
    assert connected.state == "connected" and connected.inference == "untested"
    assert connected.authenticated is None and connected.selection.selected.id == SMALL
    assert fake.generations == []
    assert manager.generate(MESSAGES).model == SMALL
    assert manager.status().inference == "verified"
    assert list(manager.stream(MESSAGES))[-1].response.content == "READY"
    assert manager.disconnect().state == "disconnected"
    with pytest.raises(ConnectionError):
        manager.generate(MESSAGES)
    restarted = build()
    assert restarted.settings() == settings and restarted.status().state == "configured"
    assert restarted.status().selection is None
    with closing(db_connect()) as db:
        saved = db.execute("SELECT preferences_json FROM ai_connection_preferences").fetchone()[0]
        assert "credential" not in saved and "connected" not in saved
    assert fake.opened == fake.closed


def test_refresh_removed_models_and_recovery_without_provider_fallback(setup):
    build, fake, _ = setup
    manager = build()
    manager.configure(ConnectionSettings(provider="ollama"))
    assert manager.connect().selection.selected.id == SMALL
    fake.generation_failure = "model_unavailable"
    with pytest.raises(ProviderError, match="unavailable"):
        manager.generate(MESSAGES)
    assert manager.status().state == "degraded"
    fake.generation_failure = None
    fake.catalogues["ollama"] = ()
    assert manager.refresh_catalogue().selection.status == "unavailable"
    fake.failure = ("provider_unavailable",)
    assert manager.refresh_catalogue().reachable is False
    fake.failure = None
    fake.catalogues["ollama"] = (model("replacement"),)
    assert manager.refresh_catalogue().selection.selected.id == "replacement"
    assert manager.generate(MESSAGES).model == "replacement"
    assert set(fake.opened) == {"ollama"}
    manager.disconnect()
    assert manager.refresh_catalogue().state == "configured"
    with pytest.raises(ConnectionError):
        manager.generate(MESSAGES)


def test_openai_requires_explicit_authorization_and_secrets_stay_out_of_settings(setup):
    build, fake, db_connect = setup
    manager = build()
    manager.configure(ConnectionSettings(provider="openai"), save=True)
    assert manager.connect().problem.code == "invalid_configuration"
    manager.set_credential(SYNTHETIC, remember=True)
    fake.failure = ("authentication_failure", 401)
    failed = manager.connect()
    assert failed.state == "error" and failed.authenticated is False
    fake.failure = None
    manager.set_credential(NEW, remember=True)
    manager.save_configuration()
    ready = manager.connect()
    assert ready.selection.selected.id == NANO and ready.authenticated is True and ready.inference == "untested"
    assert NEW not in ready.model_dump_json() and SYNTHETIC not in ready.model_dump_json()
    with pytest.raises(CloudAuthorizationRequired):
        manager.generate(MESSAGES, expected_connection=("openai", NANO))
    with pytest.raises(ConnectionError):
        manager.generate(MESSAGES, allow_cloud=True, expected_connection=("ollama", NANO))
    assert fake.generations == []
    assert manager.generate(MESSAGES, allow_cloud=True, expected_connection=("openai", NANO)).model == NANO
    with closing(db_connect()) as db:
        data = db.execute("SELECT preferences_json FROM ai_connection_preferences").fetchone()[0]
        assert SYNTHETIC not in data and NEW not in data and json.loads(data)["remember_openai"] is True
    restarted = build()
    assert restarted.status().state == "configured"
    assert restarted.status().credential.mode == "protected"
    manager.configure(ConnectionSettings(provider="ollama"))
    assert manager.status().credential is None and manager.connect().provider == "ollama"
    manager.configure(ConnectionSettings(provider="openai"))
    assert not manager.remove_credential().configured
    assert manager.connect().state == "error"
    assert fake.opened == fake.closed


@pytest.mark.parametrize("change", ["disconnect", "switch", "credential"])
def test_stale_probe_cannot_overwrite_newer_state(setup, change):
    build, fake, _ = setup
    manager = build()
    provider = "openai" if change == "credential" else "ollama"
    manager.configure(ConnectionSettings(provider=provider))
    if change == "credential":
        manager.set_credential(SYNTHETIC)
    fake.entered, fake.resume = Event(), Event()
    with ThreadPoolExecutor() as executor:
        probe = executor.submit(manager.connect)
        try:
            assert fake.entered.wait(3)
            assert manager.status().state == "connecting"
            if change == "disconnect":
                expected = manager.disconnect()
            elif change == "switch":
                expected = manager.configure(ConnectionSettings(provider="openai"))
            else:
                manager.set_credential(NEW)
                expected = manager.status()
        finally:
            fake.resume.set()
        assert probe.result(timeout=5) == expected
    assert manager.status() == expected and fake.generations == [] and fake.opened == fake.closed


def test_conversational_capability_and_known_serving_context_required():
    base = model("base:1b", size="1B")
    base = base.model_copy(update={"capabilities": base.capabilities.model_copy(update={"conversational": "unsupported"})})
    instruct = model("chat:3b", context_window=32_000, serving_context_window=4_096)
    assert select_model("ollama", (base, instruct)).selected.id == "chat:3b"
    assert select_model("ollama", (instruct,), Requirements(min_context=8_000)).status == "unavailable"


def test_in_flight_generation_keeps_its_model_but_cannot_revive_disconnected_state(setup, monkeypatch):
    build, fake, _ = setup
    manager = build()
    manager.configure(ConnectionSettings(provider="ollama"))
    assert manager.connect().selection.selected.id == SMALL
    entered, resume = Event(), Event()
    generate = FakeProvider.generate

    def held(provider, request):
        entered.set()
        assert resume.wait(5)
        return generate(provider, request)

    monkeypatch.setattr(FakeProvider, "generate", held)
    with ThreadPoolExecutor() as executor:
        run = executor.submit(manager.generate, MESSAGES)
        try:
            assert entered.wait(3)
            assert manager.disconnect().state == "disconnected"
            with pytest.raises(ConnectionError):
                manager.generate(MESSAGES)
        finally:
            resume.set()
        assert run.result(timeout=5).model == SMALL
    assert manager.status().state == "disconnected" and manager.status().inference == "untested"
    assert fake.opened == fake.closed


def test_connection_to_mocked_sdk_lists_without_paid_generation(tmp_path, monkeypatch):
    import openai
    from test_ai_providers import CloudFixture, REMOTE, SECRET

    def connect():
        db = sqlite3.connect(tmp_path / "settings.db")
        db.execute("PRAGMA foreign_keys = ON")
        return db

    with closing(connect()) as db:
        migrate(db)
    transport = CloudFixture()
    monkeypatch.setattr(openai, "DefaultHttpxClient", transport.transport)
    transport.queue = [(200, {"object": "list", "data": [{**REMOTE, "id": MINI}, {**REMOTE, "id": NANO}]})]
    credentials = CredentialStore(tmp_path / "private", environment_key=SecretStr(SECRET))
    manager = ConnectionManager(connect=connect, credentials=credentials)
    manager.configure(ConnectionSettings(provider="openai"), save=True)
    assert manager.status().state == "configured"
    choice = manager.connect()
    assert choice.state == "connected" and choice.selection.selected.id == NANO
    assert choice.inference == "untested" and choice.authenticated is True
    assert SECRET not in choice.model_dump_json()
    assert transport.calls == [("GET", "/v1/models", None)] and transport.client.is_closed
    manager.disconnect()
    assert not (tmp_path / "private").exists()


def test_round_trip_failure_does_not_publish_replacement(tmp_path):
    protector = FakeProtection()
    store = CredentialStore(tmp_path, protector=protector)
    assert store.set(SYNTHETIC, remember=True).mode == "protected"
    path = tmp_path / "openai.dpapi"
    previous = path.read_bytes()
    protector.fail_read = True
    assert store.set(NEW, remember=True).mode == "session"
    assert path.read_bytes() == previous
    protector.fail_read = False
    assert CredentialStore(tmp_path, protector=protector)._for_provider().get_secret_value() == SYNTHETIC
