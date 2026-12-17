"""Typed application defaults and non-sensitive information for Settings."""

from contextlib import closing
from dataclasses import replace
import json
import platform
import sqlite3
from typing import Annotated, Literal

from pydantic import Field, ValidationError

import config
from analytics.contracts import Contract
from database.connection import get_connection
from database.migrations import write_transaction
from database.repositories import settings
from services.import_validation import ImportLimits

ExportFormat = Literal["html", "markdown", "json"]
UploadBytes = Annotated[int, Field(gt=0)]


class Preferences(Contract):
    report_export_format: ExportFormat = "html"
    group_report_numbers: bool = False
    include_objective_in_exports: bool = True
    max_upload_bytes: UploadBytes | None = None


class PreferenceUpdate(Preferences):
    """Omitted fields are left unchanged."""


class SettingsError(ValueError):
    """Settings diagnostics omit submitted values and paths."""


class ApplicationSettings:
    def __init__(self, *, connect=get_connection, upload_ceiling=ImportLimits().max_file_bytes):
        if type(upload_ceiling) is not int or upload_ceiling < 1:
            raise SettingsError("The deployment upload limit must be a positive integer.")
        self.connect = connect
        self.upload_ceiling = upload_ceiling

    @staticmethod
    def _read(db):
        payload = settings.read(db)
        try:
            return Preferences.model_validate_json(payload) if payload is not None else Preferences()
        except ValidationError:
            raise SettingsError("Saved application preferences could not be validated.") from None

    def get(self):
        with closing(self.connect()) as db:
            return self._read(db)

    def update(self, changes: PreferenceUpdate):
        try:
            changes = PreferenceUpdate.model_validate(changes.model_dump(exclude_unset=True))
            patch = changes.model_dump(exclude_unset=True)
            override = patch.get("max_upload_bytes")
            if override is not None and override >= self.upload_ceiling:
                raise SettingsError("Choose an upload limit below the deployment limit or use the default.")
            with closing(self.connect()) as db, write_transaction(db):
                result = Preferences.model_validate({**self._read(db).model_dump(), **patch})
                settings.save(db, result.model_dump_json())
                return result
        except ValidationError:
            raise SettingsError("Invalid application preference values.") from None

    def import_limits(self, base: ImportLimits):
        preferred = self.get().max_upload_bytes
        return replace(base, max_file_bytes=min(base.max_file_bytes, self.upload_ceiling,
                                                 preferred if preferred is not None else self.upload_ceiling))


class PrivacyInformation(Contract):
    processing: str
    providers: str
    authorization: str
    credentials: str
    retention: str
    deletion: str
    cloud_connections: Literal["deferred"] = "deferred"
    google_drive: Literal["deferred"] = "deferred"
    google_oauth: Literal["deferred"] = "deferred"


def privacy_information():
    return PrivacyInformation(
        processing="Dataset imports, deterministic analytics and report assembly run locally.",
        providers="Optional Ollama inference uses a loopback endpoint. OpenAI inference sends selected context to the external provider.",
        authorization="Every OpenAI generation requires explicit authorization. Preferences do not provide cloud consent.",
        credentials="Credentials may be session-only or protected for the current Windows user using DPAPI where available.",
        retention="Datasets, versions, saved results, reports and conversations remain in managed local storage. General cleanup only covers eligible disposable cache entries.",
        deletion="Saved reports and conversations provide scoped deletion. Credential removal uses the managed AI connection. Protected sources and databases are excluded from general cleanup.",
    )


class ApplicationIdentity(Contract):
    name: str
    brand: str
    tagline: str
    website: str
    version: str | None
    python: str
    sqlite: str
    platform: str


def application_identity():
    try:
        manifest = json.loads((config.BASE_DIR / "frontend" / "package.json").read_text(encoding="utf-8"))
        version = manifest.get("version")
    except (OSError, ValueError, AttributeError):
        version = None
    return ApplicationIdentity(
        name="AI Business Analyst", brand="Nilsankar's Lab", tagline="Explore. Experiment. Discover.",
        website="https://nilsankar.vercel.app/", version=version if isinstance(version, str) else None,
        python=platform.python_version(), sqlite=sqlite3.sqlite_version, platform=platform.system(),
    )
