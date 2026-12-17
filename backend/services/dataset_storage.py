from contextlib import closing, contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
from uuid import uuid4

import pandas as pd
import pyarrow.parquet as parquet

import config
from database.connection import get_connection
from database.migrations import write_transaction
from database.repositories import dataset_columns, dataset_versions, datasets, projects
from services.import_validation import (
    ImportLimits, ImportValidationError, copy_source, parse_source, source_format,
    validate_frame, worksheet_names,
)
from services.managed_storage import _directory_chain, _metadata, _redirected, _regular


_ID = re.compile(r"[0-9a-f]{32}")
_SOURCE = re.compile(r"source\.(csv|xlsx)")
_PROCESSED = re.compile(r"[0-9a-f]{32}\.parquet")


@dataclass(frozen=True)
class ImportResult:
    dataset: dict | None
    duplicates: list[dict]


def _not_found(resource):
    return ImportValidationError("NOT_FOUND", f"{resource} was not found.", 404)


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _check_content(stream, checksum):
    stream.seek(0)
    actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != checksum:
        raise ImportValidationError("INTEGRITY_MISMATCH", "The protected artifact failed its checksum.", 409)
    stream.seek(0)


class DatasetStorage:
    def __init__(self, *, connect=get_connection, root=None, limits=None, settings=None):
        self.connect = connect
        self.root = (Path(root) if root is not None else config.ORIGINAL_DATA_DIR.parent).resolve()
        self.limits = limits or ImportLimits()
        self.settings = settings

    def import_limits(self):
        return self.settings.import_limits(self.limits) if self.settings is not None else self.limits

    def _artifact(self, area, key):
        parts = key.split("/")
        pattern = _SOURCE if area == "original" else _PROCESSED
        if len(parts) != 2 or not _ID.fullmatch(parts[0]) or not pattern.fullmatch(parts[1]):
            raise ImportValidationError("UNSAFE_STORAGE_KEY", "Invalid dataset storage key.")
        directory = self.root / area
        artifact = directory.joinpath(*parts)
        # Disallow redirects, even if a link points back inside the managed root.
        for path in (directory, artifact.parent, artifact):
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue
            if _redirected(info) or (path == artifact and not _regular(info)):
                raise ImportValidationError("UNSAFE_STORAGE_KEY", "Invalid dataset storage location.")
        if not artifact.resolve().is_relative_to(directory):
            raise ImportValidationError("UNSAFE_STORAGE_KEY", "Invalid dataset storage location.")
        return artifact

    @staticmethod
    def _stage(target):
        return target.with_name(f".{target.name}.pending")

    @staticmethod
    def _cleanup(stage, published=None):
        stage.unlink(missing_ok=True)
        if published is not None:
            published.unlink(missing_ok=True)
        try:
            stage.parent.rmdir()
        except OSError:
            pass  # A nonempty directory can contain committed versions.

    @staticmethod
    def _publish(stage, target):
        # The writer lock protects generated keys across app processes.
        # Refuse even a dangling destination and rename within one directory.
        if os.path.lexists(target):
            raise FileExistsError("A dataset artifact already exists at the generated key.")
        stage.rename(target)

    def create_project(self, name):
        with closing(self.connect()) as db, write_transaction(db):
            return dict(projects.create(db, name))

    def inspect_workbook(self, stream, filename, *, known_size=None):
        if source_format(filename) != "xlsx":
            raise ImportValidationError("UNSUPPORTED_FORMAT", "Worksheet discovery requires XLSX.", 415)
        identifier = uuid4().hex
        target = self._artifact("original", f"{identifier}/source.xlsx")
        stage = self._stage(target)
        limits = self.import_limits()
        with closing(self.connect()) as db, write_transaction(db):
            stage.parent.mkdir(parents=True)
            try:
                copy_source(stream, stage, limits, known_size)
                with stage.open("rb") as source:
                    return worksheet_names(source, limits)
            finally:
                self._cleanup(stage)

    def import_dataset(self, project_id, stream, filename, *, name=None, options=None,
                       allow_duplicate=False, known_size=None):
        kind = source_format(filename)
        dataset_id = uuid4().hex
        key = f"{dataset_id}/source.{kind}"
        target = self._artifact("original", key)
        stage = self._stage(target)
        published = None
        owns_directory = False
        limits = self.import_limits()
        try:
            with closing(self.connect()) as db, write_transaction(db):
                if projects.get(db, project_id) is None:
                    raise _not_found("Project")
                stage.parent.mkdir(parents=True)
                owns_directory = True
                checksum, size = copy_source(stream, stage, limits, known_size)
                with stage.open("rb") as source:
                    _check_content(source, checksum)
                    frame, resolved = parse_source(source, kind, limits, options)
                    _check_content(source, checksum)
                encoded = json.dumps(resolved, sort_keys=True)
                matches = []
                for row in datasets.matching_sources(db, project_id, checksum):
                    match = dict(row)
                    match["same_parse"] = (
                        match["source_format"] == kind and match["parsing_options"] == encoded
                    )
                    match["parsing_options"] = json.loads(match["parsing_options"])
                    matches.append(match)
                if matches and not allow_duplicate:
                    return ImportResult(None, matches)

                version_id = uuid4().hex
                record = {
                    "id": dataset_id, "project_id": project_id,
                    "name": name if name is not None else Path(filename).stem,
                    "original_filename": filename, "source_format": kind,
                    "source_key": key, "source_sha256": checksum, "source_size": size,
                    "worksheet": resolved.get("worksheet"), "parsing_options": encoded,
                    "active_version_id": version_id,
                }
                datasets.insert(db, record)
                self._insert_version(db, dataset_id, version_id, None, 1, kind,
                                     key, checksum, size, frame)
                self._publish(stage, target)
                published = target
                result = ImportResult(dict(datasets.get(db, project_id, dataset_id)), matches)
        except BaseException:
            if owns_directory and published is not None:
                self._rollback_published(key, stage, published)
            raise
        finally:
            if owns_directory and published is None:
                self._cleanup(stage)
        return result

    @staticmethod
    def _insert_version(db, dataset_id, version_id, parent, number, format_name,
                        key, checksum, size, frame, transformation=None, confirmation_id=None):
        dataset_versions.insert(db, {
            "id": version_id, "dataset_id": dataset_id, "version_number": number,
            "parent_version_id": parent, "storage_format": format_name, "storage_key": key,
            "sha256": checksum, "size_bytes": size, "row_count": len(frame),
            "column_count": len(frame.columns),
            "transformation_json": None if transformation is None else json.dumps(transformation, allow_nan=False),
            "confirmation_id": confirmation_id,
        })
        dataset_columns.insert(db, version_id, (
            (name, str(dtype)) for name, dtype in frame.dtypes.items()
        ))

    def get_dataset(self, project_id, dataset_id):
        with closing(self.connect()) as db:
            record = datasets.get(db, project_id, dataset_id)
            if record is None:
                raise _not_found("Dataset")
            return dict(record)

    def list_datasets(self, project_id):
        with closing(self.connect()) as db:
            return [dict(row) for row in datasets.list_for_project(db, project_id)]

    def get_version(self, project_id, dataset_id, version_id):
        with closing(self.connect()) as db:
            version = dataset_versions.get(db, project_id, dataset_id, version_id)
            if version is None:
                raise _not_found("Dataset version")
            return dict(version)

    def list_versions(self, project_id, dataset_id):
        self.get_dataset(project_id, dataset_id)
        with closing(self.connect()) as db:
            return [dict(row) for row in dataset_versions.list_for_dataset(db, project_id, dataset_id)]

    def set_active_version(self, project_id, dataset_id, version_id):
        with closing(self.connect()) as db, write_transaction(db):
            if not datasets.set_active(db, project_id, dataset_id, version_id):
                raise _not_found("Dataset version")

    @contextmanager
    def open_source(self, project_id, dataset_id):
        record = self.get_dataset(project_id, dataset_id)
        path = self._artifact("original", record["source_key"])
        with path.open("rb") as stream:
            _check_content(stream, record["source_sha256"])
            yield stream

    def verify_source(self, project_id, dataset_id):
        try:
            with self.open_source(project_id, dataset_id):
                return True
        except FileNotFoundError:
            return False
        except ImportValidationError as error:
            if error.code != "INTEGRITY_MISMATCH":
                raise
            return False

    def load_frame(self, project_id, dataset_id, version_id=None):
        record = self.get_dataset(project_id, dataset_id)
        version = self.get_version(project_id, dataset_id, version_id or record["active_version_id"])
        if version["storage_format"] != "parquet":
            with self.open_source(project_id, dataset_id) as source:
                frame, _ = parse_source(
                    source, record["source_format"], self.limits, json.loads(record["parsing_options"])
                )
                _check_content(source, version["sha256"])
            return frame
        path = self._artifact("processed", version["storage_key"])
        with path.open("rb") as stream:
            _check_content(stream, version["sha256"])
            with parquet.ParquetFile(stream) as file:
                metadata = file.metadata
                estimated_bytes = sum(
                    metadata.row_group(group).column(column).total_uncompressed_size
                    for group in range(metadata.num_row_groups)
                    for column in range(metadata.num_columns)
                )
                if (
                    metadata.num_rows > self.limits.max_rows
                    or metadata.num_columns > self.limits.max_columns
                    or estimated_bytes > self.limits.max_memory_bytes
                ):
                    raise ImportValidationError("RESOURCE_LIMIT", "The Parquet version exceeds read limits.")
                frame = file.read().to_pandas()
        validate_frame(frame, self.limits)
        return frame

    def save_version(self, project_id, dataset_id, parent_version_id, frame, *,
                     transformation=None, confirmation_id=None, expected_active=None,
                     activate=False):
        """Persist a confirmed working frame and optionally activate it in the same transaction."""
        validate_frame(frame, self.limits)
        version_id = uuid4().hex
        key = f"{dataset_id}/{version_id}.parquet"
        target = self._artifact("processed", key)
        stage = self._stage(target)
        published = None
        owns_stage = False
        try:
            with closing(self.connect()) as db, write_transaction(db):
                if dataset_versions.get(db, project_id, dataset_id, parent_version_id) is None:
                    raise _not_found("Parent dataset version")
                current = datasets.get(db, project_id, dataset_id)
                if expected_active is not None and current["active_version_id"] != expected_active:
                    raise ImportValidationError(
                        "STALE_CLEANING_PREVIEW", "The active version changed. Create a new preview.", 409
                    )
                if confirmation_id is not None and db.execute(
                    "SELECT 1 FROM dataset_versions WHERE confirmation_id = ?", (confirmation_id,)
                ).fetchone():
                    raise ImportValidationError("PREVIEW_ALREADY_CONFIRMED", "This preview was already confirmed.", 409)
                stage.parent.mkdir(parents=True, exist_ok=True)
                with stage.open("xb") as stream:
                    owns_stage = True
                    frame.to_parquet(stream, engine="pyarrow", index=False)
                    stream.flush()
                    os.fsync(stream.fileno())
                number = dataset_versions.next_number(db, dataset_id)
                self._insert_version(db, dataset_id, version_id, parent_version_id,
                                     number, "parquet", key, _digest(stage), stage.stat().st_size, frame,
                                     transformation, confirmation_id)
                if activate:
                    datasets.set_active(db, project_id, dataset_id, version_id)
                self._publish(stage, target)
                published = target
                result = dict(dataset_versions.get(db, project_id, dataset_id, version_id))
        except BaseException:
            if published is not None:
                self._rollback_published(key, stage, published)
            elif owns_stage:
                self._cleanup(stage)
            raise
        return result

    def _rollback_published(self, key, stage, published):
        # Recheck committed metadata in case commit completion was ambiguous.
        with closing(self.connect()) as db, write_transaction(db):
            if db.execute(
                "SELECT 1 FROM dataset_versions WHERE storage_key = ?", (key,)
            ).fetchone() is None:
                self._cleanup(stage, published)

    def recover_unpublished(self, *, staging_only=False):
        """Clean known staging and unregistered artifacts under the writer lock."""
        removed = 0
        with closing(self.connect()) as db, write_transaction(db):
            registered = {(row[0], row[1]) for row in db.execute("""
                SELECT CASE WHEN storage_format = 'parquet' THEN 'processed' ELSE 'original' END,
                       storage_key FROM dataset_versions
                UNION SELECT 'original', source_key FROM datasets
            """)}
            for area, pattern in (("original", _SOURCE), ("processed", _PROCESSED)):
                base = self.root / area
                if base.is_symlink() or base.is_junction() or not base.exists():
                    continue
                for folder in base.iterdir():
                    if not _ID.fullmatch(folder.name) or folder.is_symlink() or folder.is_junction() or not folder.is_dir():
                        continue
                    for artifact in folder.iterdir():
                        pending = artifact.name.startswith(".") and artifact.name.endswith(".pending")
                        name = artifact.name[1:-8] if pending else artifact.name
                        if not pattern.fullmatch(name) or (not pending and (
                            staging_only or (area, f"{folder.name}/{name}") in registered
                        )):
                            continue
                        try:
                            with _directory_chain(folder) as descriptor:
                                if not _regular(_metadata(folder, descriptor, artifact.name)):
                                    continue
                                if descriptor is None:
                                    artifact.unlink()
                                else:
                                    os.unlink(artifact.name, dir_fd=descriptor)
                                removed += 1
                        except OSError:
                            continue
        return removed
