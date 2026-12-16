"""Shared JSON envelopes and write boundaries for workspace blueprints."""

from flask import current_app, jsonify, request
from pydantic import ValidationError
from werkzeug.exceptions import BadRequest, UnsupportedMediaType

from services.import_validation import ImportValidationError


def ok(data, status=200):
    return jsonify(success=True, data=data, error=None), status


def query_fields(contract, values=None):
    values = request.args if values is None else values
    if any(len(values.getlist(key)) != 1 for key in values):
        raise ImportValidationError("INVALID_REQUEST", "Request fields must appear only once.", 400)
    return contract.model_validate(values.to_dict())


def not_found(name):
    raise ImportValidationError("NOT_FOUND", f"{name} was not found.", 404)


def local_action(allowed_origins):
    origin = request.headers.get("Origin")
    if (origin and origin not in allowed_origins) or request.headers.get("X-Local-Action") != "1":
        raise ImportValidationError("FORBIDDEN_ORIGIN", "This local action is not authorized.", 403)


def domain_error(error):
    return jsonify(error.response()), error.status


def register_errors(api, service_name, *, validation_code="INVALID_REQUEST"):
    api.register_error_handler(ImportValidationError, domain_error)

    @api.errorhandler(ValidationError)
    def validation_error(error):
        fields = [{"field": list(issue["loc"]), "rule": issue["type"]}
                  for issue in error.errors(include_input=False, include_context=False, include_url=False)]
        return domain_error(ImportValidationError(validation_code, "Check the request fields.", fields=fields))

    @api.errorhandler(BadRequest)
    @api.errorhandler(UnsupportedMediaType)
    def invalid_body(error):
        return domain_error(ImportValidationError(validation_code, "Send a valid request body.", error.code))

    @api.errorhandler(Exception)
    def processing_error(error):
        current_app.logger.error("%s processing failed (%s)", service_name, type(error).__name__)
        return domain_error(ImportValidationError("PROCESSING_FAILED", f"Unable to process the {service_name.lower()} request.", 500))
