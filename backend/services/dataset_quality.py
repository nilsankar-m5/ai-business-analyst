"""Version-scoped profiling, quality assessment and confirmed cleaning."""

import base64
from contextlib import closing
import hashlib
from heapq import nsmallest
import hmac
import json
import secrets
import time

from database.migrations import write_transaction
from database.repositories import dataset_columns
from services.data_cleaning import apply_cleaning, summarize, validate_operations
from services.data_quality import assess_data_quality
from services.dataset_profiling import ROLES, json_value, profile_dataset
from services.import_validation import ImportValidationError


def _stale():
    return ImportValidationError(
        "STALE_CLEANING_PREVIEW", "The cleaning preview no longer matches. Create a new preview.", 409
    )


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class DatasetQuality:
    """Backend entry point. Keep one instance alive to validate its outstanding previews."""

    def __init__(self, storage, *, preview_secret=None, preview_ttl_seconds=900):
        self.storage = storage
        if type(preview_ttl_seconds) is not int or not 1 <= preview_ttl_seconds <= 3600:
            raise ValueError("Preview lifetime must be between 1 and 3600 seconds.")
        self.preview_ttl_seconds = preview_ttl_seconds
        self._secret = secrets.token_bytes(32) if preview_secret is None else preview_secret

    def _selection(self, project_id, dataset_id, version_id):
        dataset = self.storage.get_dataset(project_id, dataset_id)
        version = self.storage.get_version(
            project_id, dataset_id, version_id or dataset["active_version_id"]
        )
        return dataset, version

    def _roles(self, project_id, dataset_id, version_id):
        with closing(self.storage.connect()) as db:
            return {
                row["name"]: row["semantic_role"]
                for row in dataset_columns.list_for_version(db, project_id, dataset_id, version_id)
                if row["semantic_role"] is not None
            }

    def correct_role(self, project_id, dataset_id, version_id, column, role):
        if role is not None and (not isinstance(role, str) or role not in ROLES):
            raise ImportValidationError("INVALID_SEMANTIC_ROLE", "Select a recognized semantic role.")
        with closing(self.storage.connect()) as db, write_transaction(db):
            if not dataset_columns.set_role(db, project_id, dataset_id, version_id, column, role):
                raise ImportValidationError("NOT_FOUND", "Dataset version or column was not found.", 404)

    def profile(self, project_id, dataset_id, version_id=None, *, top_values=5):
        dataset, version = self._selection(project_id, dataset_id, version_id)
        result = profile_dataset(
            self.storage.load_frame(project_id, dataset_id, version["id"]),
            dataset_id=dataset_id, version_id=version["id"],
            roles=self._roles(project_id, dataset_id, version["id"]),
            top_values=top_values, limits=self.storage.limits,
        )
        result["dataset_name"] = dataset["name"]
        result["version_number"] = version["version_number"]
        return result

    def assess(self, project_id, dataset_id, version_id=None):
        _, version = self._selection(project_id, dataset_id, version_id)
        return assess_data_quality(
            self.storage.load_frame(project_id, dataset_id, version["id"]),
            dataset_id=dataset_id, version_id=version["id"],
            roles=self._roles(project_id, dataset_id, version["id"]),
            limits=self.storage.limits,
        )

    def _encode(self, claims):
        payload = base64.urlsafe_b64encode(_canonical(claims))
        digest = hmac.digest(self._secret, payload, "sha256").hex()
        return f"{payload.decode()}.{digest}"

    def _decode(self, ticket):
        if not isinstance(ticket, str) or len(ticket) > 2048:
            raise _stale()
        payload, separator, signature = ticket.partition(".")
        expected = hmac.digest(self._secret, payload.encode(), "sha256").hex()
        if not separator or not signature.isascii() or not hmac.compare_digest(signature, expected):
            raise _stale()
        claims = json.loads(base64.urlsafe_b64decode(payload))
        if claims["expires"] <= time.time():
            raise _stale()
        return claims

    @staticmethod
    def _operation_digest(operations):
        return hashlib.sha256(_canonical([op.model_dump(mode="json") for op in operations])).hexdigest()

    @staticmethod
    def _sample(frame, position):
        if position not in frame.index:
            return None
        return {name: json_value(frame.at[position, name], max_text=160) for name in frame.columns[:12]}

    def preview(self, project_id, dataset_id, operations, version_id=None, *, sample_size=5):
        if type(sample_size) is not int or not 0 <= sample_size <= 10:
            raise ImportValidationError("INVALID_CLEANING", "Sample size must be between 0 and 10.")
        validated = validate_operations(operations)
        dataset, version = self._selection(project_id, dataset_id, version_id)
        original = self.storage.load_frame(project_id, dataset_id, version["id"])
        working, affected, counts = apply_cleaning(original, validated, self.storage.limits)
        claims = {
            "project": project_id, "dataset": dataset_id, "version": version["id"],
            "active": dataset["active_version_id"], "checksum": version["sha256"],
            "operations": self._operation_digest(validated), "expires": int(time.time()) + self.preview_ttl_seconds,
            "confirmation": secrets.token_hex(16),
        }
        samples = [{
            "row_position": int(position),
            "before": self._sample(original, position),
            "after": self._sample(working, position),
        } for position in nsmallest(sample_size, affected)]
        return {
            "dataset_id": dataset_id, "version_id": version["id"], "preview_token": self._encode(claims),
            "before": summarize(original), "after": summarize(working),
            "column_names_before": original.columns.tolist(), "column_names_after": working.columns.tolist(),
            "affected_row_count": len(affected), "affected_records": samples, "operations": counts,
            "record_preview_limits": {"rows": sample_size, "columns": 12, "text_characters": 160},
        }

    def confirm(self, project_id, dataset_id, operations, preview_token, *, confirmed, activate=False):
        if confirmed is not True or type(activate) is not bool:
            raise ImportValidationError("CONFIRMATION_REQUIRED", "Explicit cleaning confirmation is required.")
        validated = validate_operations(operations)
        claims = self._decode(preview_token)
        if (
            claims["project"] != project_id or claims["dataset"] != dataset_id
            or claims["operations"] != self._operation_digest(validated)
        ):
            raise _stale()
        dataset, version = self._selection(project_id, dataset_id, claims["version"])
        if version["sha256"] != claims["checksum"] or dataset["active_version_id"] != claims["active"]:
            raise _stale()
        original = self.storage.load_frame(project_id, dataset_id, version["id"])
        frame, affected, _ = apply_cleaning(original, validated, self.storage.limits)
        if not affected and original.columns.equals(frame.columns):
            raise ImportValidationError("NO_CLEANING_CHANGES", "The operations leave the dataset unchanged.")
        return self.storage.save_version(
            project_id, dataset_id, version["id"], frame,
            transformation=[operation.model_dump(mode="json") for operation in validated],
            confirmation_id=claims["confirmation"], expected_active=claims["active"], activate=activate,
        )
