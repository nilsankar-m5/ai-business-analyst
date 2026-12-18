"""Process-local connection lifecycle. No network work runs under the state lock."""

from contextlib import closing, contextmanager
from datetime import UTC, datetime
from threading import RLock
from typing import Literal

from pydantic import Field, ValidationError

import config
from ai.contracts import Contract, GenerationRequest, ModelId, ModelMetadata, OllamaConfig, OpenAIConfig, ProviderId, ProviderProblem
from ai.credentials import CredentialStatus, CredentialStore
from ai.exceptions import ProviderError
from ai.model_selection import POLICY, Requirements, Selection, select_model
from ai.providers.ollama_provider import OllamaProvider
from ai.providers.openai_provider import OpenAIProvider
from database.connection import get_connection
from database.migrations import write_transaction
from database.repositories import ai_preferences


class ConnectionSettings(Contract):
    provider: ProviderId | None = None
    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    remember_openai: bool = False
    ollama_preferences: tuple[ModelId, ...] = Field(default=(), max_length=16)
    openai_preferences: tuple[ModelId, ...] = Field(default=(), max_length=16)
    policy: Literal["compatible-models-v1"] = POLICY


class ConnectionStatus(Contract):
    state: Literal["disconnected", "configured", "testing", "connecting", "connected", "degraded", "error"]
    provider: ProviderId | None = None
    reachable: bool | None = None
    authenticated: bool | None = None
    inference: Literal["untested", "verified"] = "untested"
    credential: CredentialStatus | None = None
    selection: Selection | None = None
    catalogue: tuple[ModelMetadata, ...] = ()
    problem: ProviderProblem | None = None
    last_verified_at: datetime | None = None


class ConnectionError(Exception):
    """A safe local state or authorization error."""


class CloudAuthorizationRequired(ConnectionError):
    """Cloud generation needs permission for this request."""


def _default_provider(settings, credential):
    if settings.provider == "ollama":
        return OllamaProvider(settings.ollama)
    if settings.provider == "openai" and credential is not None:
        return OpenAIProvider(OpenAIConfig(api_key=credential))
    raise ConnectionError("Configure a credential for the selected OpenAI connection.")


class ConnectionManager:
    def __init__(self, *, connect=get_connection, credentials=None, provider_factory=_default_provider):
        self._connect = connect
        self._credentials = credentials if credentials is not None else CredentialStore(config.STORAGE_DIR / "credentials")
        self._factory = provider_factory
        self._lock = RLock()
        self._epoch = 0
        self._active_credential = None
        self._wants_connection = False
        self._requirements = Requirements()
        self._override = None
        with closing(self._connect()) as db:
            saved = ai_preferences.read(db)
        self._settings = ConnectionSettings.model_validate_json(saved) if saved else ConnectionSettings()
        self._status = self._initial_status()

    def _initial_status(self):
        provider = self._settings.provider
        return ConnectionStatus(provider=provider, state="configured" if provider else "disconnected")

    def _save(self, settings):
        with closing(self._connect()) as db, write_transaction(db):
            ai_preferences.save(db, settings.model_dump_json())

    def settings(self):
        with self._lock:
            return self._settings

    def status(self):
        with self._lock:
            credential = self._credentials.status() if self._settings.provider == "openai" else None
            return self._status.model_copy(update={"credential": credential})

    def configure(self, settings: ConnectionSettings, *, save=False):
        validated = ConnectionSettings.model_validate(settings.model_dump())
        with self._lock:
            if save:
                self._save(validated)
            self._settings = validated
            self._wants_connection = False
            self._active_credential = None
            self._epoch += 1
            self._status = self._initial_status()
            return self.status()

    def configure_provider(self, provider, *, endpoint=None, remember_openai=None, save=True):
        with self._lock:
            data = self._settings.model_dump()
            data["provider"] = provider
            if endpoint is not None:
                data["ollama"]["endpoint"] = endpoint
            if remember_openai is not None:
                data["remember_openai"] = remember_openai
            updated = ConnectionSettings.model_validate(data)
            if updated != self._settings:
                return self.configure(updated, save=save)
            if save:
                self._save(updated)
            return self.status()

    def credential_status(self):
        return self._credentials.status()

    def save_configuration(self):
        with self._lock:
            self._save(self._settings)
            return self._settings

    def _credential_changed(self):
        if self._settings.provider == "openai":
            self._wants_connection = False
            self._active_credential = None
            self._epoch += 1
            self._status = self._initial_status()

    def set_credential(self, value, *, remember=None):
        with self._lock:
            requested = self._settings.remember_openai if remember is None else remember
            status = self._credentials.set(value, remember=requested)
            self._settings = self._settings.model_copy(update={"remember_openai": requested})
            self._credential_changed()
            return status

    def clear_session_credential(self):
        with self._lock:
            status = self._credentials.clear_session()
            self._credential_changed()
            return status

    def remove_credential(self):
        with self._lock:
            status = self._credentials.remove()
            self._credential_changed()
            return status

    def reset_configuration(self):
        with self._lock:
            self._credentials.forget_after_reset()
            self.configure(ConnectionSettings())
            self._requirements = Requirements()
            self._override = None

    def disconnect(self):
        with self._lock:
            self._wants_connection = False
            self._active_credential = None
            self._epoch += 1
            self._status = ConnectionStatus(provider=self._settings.provider, state="disconnected")
            return self.status()

    def test_connection(self):
        return self._probe(Requirements(), None, activate=False)

    def connect(self, requirements: Requirements = Requirements(), *, override: ModelId | None = None):
        return self._probe(requirements, override, activate=True)

    def refresh_catalogue(self):
        with self._lock:
            active = self._wants_connection
            arguments = self._requirements, self._override
            expected = self._epoch
        return self._probe(*arguments, activate=active, expected=expected)

    def _probe(self, requirements, override, *, activate, expected=None):
        with self._lock:
            if expected is not None and expected != self._epoch:
                return self.status()
            settings = self._settings
            provider_id = settings.provider
            if provider_id is None:
                raise ConnectionError("Select a provider before testing or connecting.")
            credential = self._credentials._for_provider() if provider_id == "openai" else None
            self._epoch += 1
            self._active_credential = None
            epoch = self._epoch
            self._wants_connection = activate
            self._requirements, self._override = requirements, override
            self._status = ConnectionStatus(provider=provider_id, state="connecting" if activate else "testing")
        if provider_id == "openai" and credential is None:
            failure = ProviderError(provider_id, "invalid_configuration")
            result = ConnectionStatus(provider=provider_id, state="error", problem=failure.problem)
        else:
            result = self._inspect(settings, credential, requirements, override, activate)
        with self._lock:
            if epoch == self._epoch:
                self._status = result
                self._active_credential = credential if result.state == "connected" else None
            return self.status()

    def _inspect(self, settings, credential, requirements, override, activate):
        provider_id = settings.provider
        try:
            with self._factory(settings, credential) as provider:
                catalogue = provider.catalogue()
                preferences = settings.ollama_preferences if provider_id == "ollama" else settings.openai_preferences
                choice = select_model(provider_id, catalogue, requirements, override=override, preferences=preferences)
        except ProviderError as failure:
            code = failure.problem.code
            # Only an HTTP response proves reachability. Denied requests do not prove authentication.
            return ConnectionStatus(
                provider=provider_id, state="error", problem=failure.problem,
                reachable=True if failure.problem.status_code else (
                    False if code in {"provider_unavailable", "connection_timeout"} else None
                ),
                authenticated=False if provider_id == "openai" and code == "authentication_failure" else None,
            )
        state = "configured" if not activate else ("connected" if choice.selected else "degraded")
        return ConnectionStatus(provider=provider_id, state=state, reachable=True,
                                authenticated=True if provider_id == "openai" else None,
                                catalogue=catalogue, selection=choice, last_verified_at=datetime.now(UTC))

    @contextmanager
    def _lease(self, messages, options, *, allow_cloud, streaming, expected_connection=None):
        with self._lock:
            status = self._status
            settings = self._settings
            if status.state != "connected" or status.selection is None or status.selection.selected is None:
                raise ConnectionError("Connect a compatible model before requesting generation.")
            if settings.provider == "openai" and allow_cloud is not True:
                raise CloudAuthorizationRequired("Authorize this OpenAI diagnostic explicitly.")
            model = status.selection.selected
            if expected_connection is not None and expected_connection != (status.provider, model.id):
                raise ConnectionError("The selected provider or model changed.")
            try:
                request = GenerationRequest(**{**options, "model": model.id, "messages": messages})
            except ValidationError:
                raise ProviderError(model.provider, "invalid_request") from None
            caps = model.capabilities
            if (streaming and caps.streaming != "supported") or (
                request.tools and caps.tool_calling != "supported"
            ) or (request.structured_output is not None and caps.structured_output != "supported") or (
                request.temperature is not None and caps.temperature == "unsupported"
            ):
                raise ProviderError(model.provider, "unsupported_capability")
            if caps.max_output_tokens is not None and request.max_output_tokens > caps.max_output_tokens:
                raise ProviderError(model.provider, "limit_exceeded")
            credential = self._active_credential
            epoch = self._epoch
        try:
            with self._factory(settings, credential) as provider:
                yield provider, request, epoch
        except ProviderError as error:
            if error.problem.code in {"provider_unavailable", "authentication_failure", "model_unavailable",
                                       "connection_timeout", "read_timeout", "interrupted_stream"}:
                with self._lock:
                    if self._epoch == epoch:
                        self._active_credential = None
                        self._status = self._status.model_copy(update={
                            "state": "degraded", "problem": error.problem, "inference": "untested",
                            "reachable": False if error.problem.code in {
                                "provider_unavailable", "connection_timeout",
                            } else self._status.reachable,
                            "authenticated": False if error.problem.code == "authentication_failure"
                            else self._status.authenticated,
                        })
            raise

    def _record_inference(self, epoch, completed):
        if completed:
            with self._lock:
                if self._epoch == epoch and self._status.state == "connected":
                    self._status = self._status.model_copy(update={"inference": "verified"})

    def generate(self, messages, *, allow_cloud=False, expected_connection=None, **options):
        with self._lease(messages, options, allow_cloud=allow_cloud, streaming=False,
                         expected_connection=expected_connection) as (provider, request, epoch):
            response = provider.generate(request)
        self._record_inference(epoch, response.status == "completed")
        return response

    def stream(self, messages, *, allow_cloud=False, **options):
        with closing(self.prepared_stream(messages, allow_cloud=allow_cloud, **options)) as events:
            next(events)
            yield from events

    def prepared_stream(self, messages, *, allow_cloud=False, **options):
        """Admit and pin a stream before yielding metadata, then begin provider IO on iteration."""
        final = None
        with self._lease(messages, options, allow_cloud=allow_cloud, streaming=True) as (provider, request, epoch):
            yield provider.id, request.model
            with closing(provider.stream(request)) as events:
                for event in events:
                    if event.type == "finished":
                        final = event
                        break
                    yield event
        if final is None:
            raise ProviderError(provider.id, "interrupted_stream")
        self._record_inference(epoch, final.response.status == "completed")
        yield final
