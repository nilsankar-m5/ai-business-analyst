from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
import os
from shutil import disk_usage
from types import SimpleNamespace
from subprocess import run
from uuid import uuid4

import pytest
from pydantic import ValidationError

from config import APP_VERSION
from ai.connection import ConnectionManager, ConnectionSettings
from ai.credentials import CredentialStore
from services.application_settings import ApplicationSettings, PreferenceUpdate, Preferences, SettingsError, application_identity, privacy_information
from services.dataset_storage import DatasetStorage
from services.executive_reports import ExecutiveReports
from services.import_validation import ImportLimits, ImportValidationError
from services.managed_storage import ManagedStorage, StorageError
from test_business_intelligence import fixture, imported
from test_executive_reports import report_request, save_statistics
from test_tool_executor import SOURCE, workspace


def test_preferences_defaults_validation_and_reopen(workspace):
    storage, _, _ = fixture(workspace)
    service = ApplicationSettings(connect=storage.connect, upload_ceiling=400)
    assert service.get() == Preferences()
    assert service.import_limits(ImportLimits(max_file_bytes=500)).max_file_bytes == 400
    for value in ({"report_export_format": "pdf"}, {"max_upload_bytes": True}, {"group_report_numbers": "yes"},
                  {"include_objective_in_exports": None}, {"cloud_authorized": True}, {"api_key": "placeholder"}):
        with pytest.raises(ValidationError):
            PreferenceUpdate(**value)
    with pytest.raises(SettingsError, match="below"):
        service.update(PreferenceUpdate(max_upload_bytes=401))
    assert service.update(PreferenceUpdate(report_export_format="json", max_upload_bytes=250)).report_export_format == "json"
    reopened = ApplicationSettings(connect=storage.connect, upload_ceiling=400)
    assert reopened.get().max_upload_bytes == 250 and reopened.get().report_export_format == "json"
    assert reopened.import_limits(ImportLimits(max_file_bytes=200)).max_file_bytes == 200
    prefs = reopened.update(PreferenceUpdate(max_upload_bytes=None, group_report_numbers=True))
    assert prefs.max_upload_bytes is None and prefs.report_export_format == "json" and prefs.group_report_numbers


def test_upload_preference_does_not_limit_existing_reads(workspace):
    storage, _, scope = fixture(workspace)
    settings = ApplicationSettings(connect=storage.connect)
    managed = DatasetStorage(connect=storage.connect, root=storage.root, settings=settings)
    settings.update(PreferenceUpdate(max_upload_bytes=40))
    with pytest.raises(ImportValidationError) as error:
        managed.import_dataset(scope.project_id, BytesIO(SOURCE), "limited.csv")
    assert error.value.code == "FILE_TOO_LARGE"
    assert managed.load_frame(scope.project_id, scope.dataset_id, scope.version_id).shape == (4, 6)
    with managed.open_source(scope.project_id, scope.dataset_id) as stream:
        assert sha256(stream.read()).digest() == sha256(SOURCE).digest()


def test_export_preferences_affect_saved_report_output(workspace):
    storage, _, initial = fixture(workspace)
    scope = imported(storage, initial.project_id, b"revenue\n10000\n12000\n")
    source = save_statistics(storage, scope)
    service = ExecutiveReports(storage)
    report = service.create(scope, report_request(source))
    assert service.export(scope, report.id).filename.endswith(".html")
    prefs = ApplicationSettings(connect=storage.connect)
    prefs.update(PreferenceUpdate(report_export_format="markdown", group_report_numbers=True,
                                  include_objective_in_exports=False))
    text = service.export(scope, report.id)
    assert text.filename.endswith(".md") and b"Value 11,000.0" in text.content
    assert report.objective.encode() not in text.content
    structured = json.loads(service.export(scope, report.id, "json").content)["report"]
    assert structured["objective"] == "Omitted by export preference."
    assert structured["sections"] == report.model_dump(mode="json")["sections"]
    assert service.get(scope, report.id).objective == report.objective


def populate(root, name, content):
    file = root / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(content)
    return file


def cache_file(root, *, old=True):
    file = populate(root, "cache/disposable/scratch-" + uuid4().hex + ".tmp", b"scratch")
    if old:
        os.utime(file, (1, 1))
    return file


def test_inventory_counts_only_managed_regular_files(tmp_path):
    root = tmp_path / "app-storage"
    for path, size in {
        "datasets/original/a/source.csv": 3, "datasets/processed/a/version.parquet": 5,
        "database/business_analyst.db": 8, "database/business_analyst.db-wal": 2,
        "reports/executive.md": 4, "cache/example": 6, "logs/service.log": 1,
        "database/unrelated.db": 100, "credentials/secret": 200, "other/private": 300,
    }.items():
        populate(root, path, b"a" * size)
    result = ManagedStorage(root=root).overview()
    assert result.location == str(root) and result.total_managed_bytes == 29
    assert result.areas["database"].files == 2
    assert result.areas["originals"].bytes == 3 and result.areas["processed"].bytes == 5
    assert result.disk_capacity_bytes == disk_usage(root).total and result.disk_free_bytes > 0
    assert "private" not in result.model_dump_json() and "secret" not in result.model_dump_json()


def test_cleanup_confirmation_stale_replacement_and_expiration(tmp_path):
    root = tmp_path / "app-storage"
    service = ManagedStorage(root=root)
    disposable = cache_file(root)
    stale = cache_file(root)
    fresh = cache_file(root, old=False)
    arbitrary = populate(root, "cache/disposable/private.tmp", b"preserve")
    original = populate(root, "datasets/original/a/source.csv", b"original")
    report = populate(root, "reports/saved.html", b"report")
    db = populate(root, "database/business_analyst.db", b"db")
    plan = service.preview_cleanup()
    assert plan.files == 2 and plan.bytes == 14
    with pytest.raises(StorageError, match="Confirm"):
        service.cleanup(plan.confirmation_id, confirmed=False)
    with pytest.raises(StorageError, match="Confirm"):
        service.cleanup(uuid4(), confirmed=True)
    stale.write_bytes(b"replacement must survive")
    result = service.cleanup(plan.confirmation_id, confirmed=True)
    assert (result.deleted_files, result.deleted_bytes, result.skipped_files) == (1, 7, 1)
    assert not disposable.exists() and all(f.exists() for f in (fresh, arbitrary, stale, original, report, db))
    assert original.read_bytes() == b"original" and db.read_bytes() == b"db"
    with pytest.raises(StorageError, match="Confirm"):
        service.cleanup(plan.confirmation_id, confirmed=True)
    now = [1]
    expiring = ManagedStorage(root=root, clock=lambda: now[0])
    plan = expiring.preview_cleanup()
    now[0] += plan.expires_in_seconds
    with pytest.raises(StorageError, match="expired"):
        expiring.cleanup(plan.confirmation_id, confirmed=True)


def test_storage_does_not_follow_redirects_or_hardlinks(tmp_path):
    root = tmp_path / "app-storage"
    outside = tmp_path / "unrelated"
    victim = populate(outside, "scratch-" + uuid4().hex + ".tmp", b"preserved")
    os.utime(victim, (1, 1))
    directory = root / "cache"
    directory.mkdir(parents=True)
    try:
        (directory / "disposable").symlink_to(outside, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            pytest.skip("The test environment does not permit symbolic links.")
        junction = run(["powershell.exe", "-NoProfile", "-Command",
                        "New-Item -ItemType Junction -Path $env:M123_TEST_LINK -Target $env:M123_TEST_TARGET -ErrorAction Stop | Out-Null"],
                       env={**os.environ, "M123_TEST_LINK": str(directory / "disposable"),
                            "M123_TEST_TARGET": str(outside)}, capture_output=True)
        if junction.returncode != 0:
            pytest.skip("The test environment blocks symbolic links and Windows junctions.")
    service = ManagedStorage(root=root)
    result = service.overview()
    assert result.areas["cache"].bytes == 0 and result.areas["cache"].skipped >= 1
    with pytest.raises(StorageError, match="unsafe"):
        service.preview_cleanup()
    assert victim.read_bytes() == b"preserved"


def test_hardlinked_cache_and_traversal_are_rejected(tmp_path, monkeypatch):
    root = tmp_path / "app-storage"
    outside = populate(tmp_path, "unrelated/file", b"preserve")
    os.utime(outside, (1, 1))
    directory = root / "cache" / "disposable"
    directory.mkdir(parents=True)
    linked = directory / ("scratch-" + uuid4().hex + ".tmp")
    try:
        os.link(outside, linked)
    except PermissionError:
        from services import managed_storage
        linked.write_bytes(outside.read_bytes())
        os.utime(linked, (1, 1))
        real = managed_storage._metadata

        def metadata(path, descriptor, name):
            stat = real(path, descriptor, name)
            if name == linked.name:
                return SimpleNamespace(st_mode=stat.st_mode, st_nlink=2)
            return stat

        monkeypatch.setattr(managed_storage, "_metadata", metadata)
    service = ManagedStorage(root=root)
    assert service.preview_cleanup().files == 0
    assert service.overview().areas["cache"].skipped == 1
    assert linked.read_bytes() == outside.read_bytes()
    with pytest.raises(StorageError, match="filename"):
        ManagedStorage(root=root, database_name="../unrelated.db")


def test_reparse_metadata_blocks_descent_and_cleanup(tmp_path, monkeypatch):
    import stat
    from pathlib import Path
    from services import managed_storage

    root = tmp_path / "app-storage"
    file = cache_file(root)
    path = file.parent
    if os.name == "nt":
        original = Path.lstat

        def lstat(candidate):
            result = original(candidate)
            if candidate == path:
                return SimpleNamespace(st_mode=result.st_mode, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            return result

        monkeypatch.setattr(Path, "lstat", lstat)
    metadata = managed_storage._metadata

    def reparse(candidate, descriptor, name):
        result = metadata(candidate, descriptor, name)
        if candidate / name == path:
            return SimpleNamespace(st_mode=result.st_mode, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        return result

    monkeypatch.setattr(managed_storage, "_metadata", reparse)
    service = ManagedStorage(root=root)
    assert service.overview().areas["cache"].bytes == 0 and file.read_bytes() == b"scratch"
    if os.name == "nt":
        with pytest.raises(StorageError, match="unsafe"):
            service.preview_cleanup()


def test_cleanup_never_deletes_saved_results(workspace, tmp_path):
    storage, _, scope = fixture(workspace)
    reports = ExecutiveReports(storage)
    report = reports.create(scope, report_request(save_statistics(storage, scope)))
    root = tmp_path / "managed"
    cached = cache_file(root)
    service = ManagedStorage(root=root)
    plan = service.preview_cleanup()
    assert service.cleanup(plan.confirmation_id, confirmed=True).deleted_files == 1 and not cached.exists()
    assert reports.get(scope, report.id) == report
    with storage.open_source(scope.project_id, scope.dataset_id) as stream:
        assert stream.read() == SOURCE


def test_information_and_ai_credentials_remain_separate(workspace, tmp_path):
    from pydantic import SecretStr
    from test_ai_connection import FakeProtection

    storage, _, _ = fixture(workspace)
    service = ApplicationSettings(connect=storage.connect)
    vault = CredentialStore(tmp_path / "secrets", protector=FakeProtection())
    manager = ConnectionManager(connect=storage.connect, credentials=vault)
    manager.configure(ConnectionSettings(provider="openai", remember_openai=True), save=True)
    secret = "test-credential-nondisclosure"
    manager.set_credential(SecretStr(secret), remember=True)
    service.update(PreferenceUpdate(report_export_format="json"))
    assert manager.settings().provider == "openai" and manager.credential_status().configured
    assert secret not in manager.credential_status().model_dump_json()
    information = privacy_information()
    assert information.cloud_connections == "deferred" and "explicit authorization" in information.authorization
    identity = application_identity()
    assert identity.website == "https://nilsankar.vercel.app/" and identity.version == APP_VERSION
    with closing(storage.connect()) as db:
        public = db.execute("SELECT preferences_json FROM application_preferences").fetchone()[0]
        assert secret not in public and "openai" not in public
    assert not manager.remove_credential().configured
    assert service.get().report_export_format == "json"
