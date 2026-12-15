"""HTTP adapters for the local project and dataset services."""

from contextlib import closing

from flask import Blueprint, current_app, jsonify, request
from pydantic import ValidationError
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge, UnsupportedMediaType

from api.dataset_contracts import (
    Activate, Browse, Clean, DatasetList, Pagination, ProjectCreate, RoleCorrection,
    Scope, Upload, VersionScope,
)
from database.repositories import dataset_columns, projects
from services.data_cleaning import CleaningOperation
from services.dataset_browser import browse_records
from services.dataset_profiling import ROLES
from services.import_validation import ImportValidationError
from pydantic import TypeAdapter


def _ok(data, status=200):
    return jsonify(success=True, data=data, error=None), status


def _query(contract, values=None):
    values = request.args if values is None else values
    if any(len(values.getlist(key)) != 1 for key in values):
        raise ImportValidationError("INVALID_REQUEST", "Request fields must appear only once.", 400)
    return contract.model_validate(values.to_dict())


def _body(contract):
    return contract.model_validate(request.get_json())


def _not_found(name):
    raise ImportValidationError("NOT_FOUND", f"{name} was not found.", 404)


def _public_dataset(row):
    return {key: row[key] for key in (
        "id", "project_id", "name", "original_filename", "source_format",
        "source_sha256", "source_size", "worksheet", "active_version_id", "created_at", "updated_at",
    )}


def _public_version(row):
    return {key: row[key] for key in (
        "id", "dataset_id", "version_number", "parent_version_id", "storage_format",
        "sha256", "size_bytes", "row_count", "column_count", "created_at",
    )}


def dataset_api(storage, quality, allowed_origins):
    api = Blueprint("dataset_api", __name__, url_prefix="/api/v1")

    @api.before_request
    def enforce_boundary():
        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            origin = request.headers.get("Origin")
            if (origin and origin not in allowed_origins) or request.headers.get("X-Local-Action") != "1":
                raise ImportValidationError("FORBIDDEN_ORIGIN", "This local action is not authorized.", 403)
            request.max_content_length = (
                storage.limits.max_request_bytes if request.endpoint in {
                    "dataset_api.upload_file", "dataset_api.discover_worksheets"
                } else 128_000
            )
            request.max_form_parts = 12
            request.max_form_memory_size = 256_000

    @api.errorhandler(ImportValidationError)
    def domain_error(error):
        return jsonify(error.response()), error.status

    @api.errorhandler(ValidationError)
    def validation_error(error):
        fields = [{"field": list(issue["loc"]), "rule": issue["type"]}
                  for issue in error.errors(include_input=False, include_context=False, include_url=False)]
        return domain_error(ImportValidationError("INVALID_REQUEST", "Check the request fields.", fields=fields))

    @api.errorhandler(BadRequest)
    @api.errorhandler(UnsupportedMediaType)
    def invalid_body(error):
        return domain_error(ImportValidationError("INVALID_REQUEST", "Send a valid request body.", error.code))

    @api.errorhandler(RequestEntityTooLarge)
    def oversized(_error):
        if request.endpoint in {"dataset_api.upload_file", "dataset_api.discover_worksheets"}:
            return domain_error(ImportValidationError(
                "FILE_TOO_LARGE", "The upload request exceeds the allowed size.", 413,
                maximum_size_bytes=storage.limits.max_file_bytes, actual_size_bytes=None,
                maximum_request_bytes=storage.limits.max_request_bytes,
            ))
        return domain_error(ImportValidationError("REQUEST_TOO_LARGE", "The request exceeds the allowed size.", 413))

    @api.errorhandler(Exception)
    def processing_error(error):
        current_app.logger.error("Dataset processing failed (%s)", type(error).__name__)
        return domain_error(ImportValidationError("PROCESSING_FAILED", "Unable to process the dataset request.", 500))

    @api.get("/home/summary")
    def home_summary():
        with closing(storage.connect()) as db, db:
            return _ok(projects.summary(db))

    @api.route("/projects", methods=["GET", "POST"])
    def project_list():
        if request.method == "POST":
            return _ok(storage.create_project(_body(ProjectCreate).name), 201)
        query = _query(Pagination)
        with closing(storage.connect()) as db:
            return _ok({
                "items": [dict(row) for row in projects.list_page(db, query.page_size, (query.page - 1) * query.page_size)],
                "page": query.page, "page_size": query.page_size, "total": projects.count(db),
            })

    @api.get("/projects/<project_id>")
    @api.get("/projects/<project_id>/summary")
    def project_detail(project_id):
        with closing(storage.connect()) as db:
            row = projects.get(db, project_id)
            if row is None:
                _not_found("Project")
            result = dict(row)
            if request.path.endswith("/summary"):
                result.update(dataset_count=db.execute(
                    "SELECT COUNT(*) FROM datasets WHERE project_id = ?", (project_id,)
                ).fetchone()[0])
            return _ok(result)

    @api.get("/datasets/import/options")
    def import_options():
        return _ok({
            "formats": ["csv", "xlsx"], "encodings": ["utf-8", "utf-8-sig", "utf-16", "cp1252", "latin-1"],
            "delimiters": [",", ";", "\t", "|"], "max_file_bytes": storage.limits.max_file_bytes,
            "max_request_bytes": storage.limits.max_request_bytes,
        })

    def file_part():
        files = request.files.getlist("file")
        if len(files) != 1 or set(request.files) != {"file"} or not files[0].filename:
            raise ImportValidationError("INVALID_REQUEST", "Select exactly one file.", 400)
        file = files[0]
        size = file.stream.seek(0, 2)
        file.stream.seek(0)
        return file, size

    @api.post("/datasets/import/worksheets")
    def discover_worksheets():
        file, size = file_part()
        if request.form:
            raise ImportValidationError("INVALID_REQUEST", "Only a file is required for discovery.", 400)
        return _ok({"worksheets": storage.inspect_workbook(file.stream, file.filename, known_size=size)})

    @api.post("/datasets/import")
    def upload_file():
        file, size = file_part()
        fields = _query(Upload, request.form)
        options = fields.model_dump(include={"worksheet", "delimiter", "encoding"}, exclude_none=True)
        result = storage.import_dataset(fields.project_id, file.stream, file.filename, name=fields.name,
                                        options=options, allow_duplicate=fields.allow_duplicate == "true",
                                        known_size=size)
        if result.dataset is None:
            raise ImportValidationError(
                "DUPLICATE_SOURCE", "An identical source already exists. Confirm to import a separate dataset.",
                409, matches=result.duplicates,
            )
        return _ok({"dataset": _public_dataset(result.dataset), "duplicates": result.duplicates}, 201)

    @api.get("/datasets")
    def list_datasets():
        query = _query(DatasetList)
        with closing(storage.connect()) as db:
            if projects.get(db, query.project_id) is None:
                _not_found("Project")
            items, total = projects.dataset_page(db, query.project_id, query.page_size,
                                                 (query.page - 1) * query.page_size)
        return _ok({"items": [_public_dataset(row) for row in items], "total": total,
                    "page": query.page, "page_size": query.page_size})

    @api.get("/datasets/<dataset_id>")
    def dataset_detail(dataset_id):
        return _ok(_public_dataset(storage.get_dataset(_query(Scope).project_id, dataset_id)))

    def resolve(dataset_id, scope):
        dataset = storage.get_dataset(scope.project_id, dataset_id)
        version = storage.get_version(scope.project_id, dataset_id, scope.version_id or dataset["active_version_id"])
        return dataset, version

    @api.get("/datasets/<dataset_id>/versions")
    def versions(dataset_id):
        project = _query(Scope).project_id
        return _ok([_public_version(row) for row in storage.list_versions(project, dataset_id)])

    @api.get("/datasets/<dataset_id>/versions/<version_id>")
    def version_detail(dataset_id, version_id):
        return _ok(_public_version(storage.get_version(_query(Scope).project_id, dataset_id, version_id)))

    @api.route("/datasets/<dataset_id>/active-version", methods=["GET", "PATCH"])
    def active_version(dataset_id):
        if request.method == "PATCH":
            fields = _body(Activate)
            storage.set_active_version(fields.project_id, dataset_id, fields.version_id)
            return _ok(_public_version(storage.get_version(fields.project_id, dataset_id, fields.version_id)))
        _, version = resolve(dataset_id, _query(VersionScope))
        if "version_id" in request.args:
            raise ImportValidationError("INVALID_REQUEST", "This endpoint returns the active version.", 400)
        return _ok(_public_version(version))

    @api.get("/datasets/<dataset_id>/preview")
    def preview_records(dataset_id):
        scope = _query(Browse)
        _, version = resolve(dataset_id, scope)
        frame = storage.load_frame(scope.project_id, dataset_id, version["id"])
        return _ok({"version_id": version["id"], **browse_records(frame, scope)})

    @api.get("/datasets/<dataset_id>/columns")
    def columns(dataset_id):
        scope = _query(VersionScope)
        _, version = resolve(dataset_id, scope)
        with closing(storage.connect()) as db:
            return _ok([dict(row) for row in dataset_columns.list_for_version(
                db, scope.project_id, dataset_id, version["id"]
            )])

    @api.patch("/datasets/<dataset_id>/columns/role")
    def correct_role(dataset_id):
        fields = _body(RoleCorrection)
        quality.correct_role(fields.project_id, dataset_id, fields.version_id, fields.column, fields.role)
        return _ok({"version_id": fields.version_id, "column": fields.column, "role": fields.role})

    @api.get("/datasets/<dataset_id>/profile")
    @api.get("/datasets/<dataset_id>/profile/columns/<int:position>")
    def profile(dataset_id, position=None):
        scope = _query(VersionScope)
        result = quality.profile(scope.project_id, dataset_id, scope.version_id)
        if position is None:
            return _ok(result)
        if position >= len(result["columns"]):
            _not_found("Column")
        return _ok({"version_id": result["version_id"], "column": result["columns"][position]})

    @api.get("/datasets/<dataset_id>/quality")
    def issues(dataset_id):
        scope = _query(VersionScope)
        return _ok(quality.assess(scope.project_id, dataset_id, scope.version_id))

    @api.get("/datasets/clean/options")
    def cleaning_options():
        return _ok({"operation_schema": TypeAdapter(CleaningOperation).json_schema(),
                    "roles": sorted(ROLES), "preview_ttl_seconds": quality.preview_ttl_seconds})

    @api.post("/datasets/<dataset_id>/clean")
    def clean(dataset_id):
        fields = _body(Clean)
        if fields.mode == "preview":
            if fields.preview_token is not None or fields.confirmed or fields.activate:
                raise ImportValidationError("INVALID_REQUEST", "Preview does not accept confirmation or activation.", 400)
            return _ok(quality.preview(fields.project_id, dataset_id, fields.operations, fields.version_id,
                                      sample_size=fields.sample_size))
        if fields.version_id is not None:
            raise ImportValidationError("INVALID_REQUEST", "Confirmation uses the version bound to its token.", 400)
        return _ok(_public_version(quality.confirm(
            fields.project_id, dataset_id, fields.operations, fields.preview_token,
            confirmed=fields.confirmed, activate=fields.activate,
        )), 201)

    @api.get("/datasets/<dataset_id>/integrity")
    def source_integrity(dataset_id):
        project = _query(Scope).project_id
        dataset = storage.get_dataset(project, dataset_id)
        return _ok({"verified": storage.verify_source(project, dataset_id), "sha256": dataset["source_sha256"]})

    return api
