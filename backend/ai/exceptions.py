"""Expose stable, redacted provider diagnostics only."""

from ai.contracts import ErrorCode, ProviderId, ProviderProblem


_MESSAGES: dict[ErrorCode, str] = {
    "provider_unavailable": "The provider could not be reached.",
    "invalid_configuration": "The provider configuration or endpoint is invalid.",
    "authentication_failure": "The provider rejected the supplied credentials.",
    "permission_denied": "The provider denied access to this operation.",
    "model_unavailable": "The selected model is unavailable.",
    "unsupported_capability": "The selected model or provider does not support the requested capability.",
    "invalid_request": "The provider rejected the request.",
    "limit_exceeded": "A request, context, or output limit was exceeded.",
    "rate_limited": "The provider rate limit was reached.",
    "quota_restricted": "The provider blocked the request because of quota or billing restrictions.",
    "connection_timeout": "The connection to the provider timed out.",
    "read_timeout": "The provider response timed out.",
    "interrupted_stream": "The provider stream ended before a terminal response.",
    "malformed_response": "The provider returned an invalid response.",
    "internal_provider_failure": "The provider could not complete the operation.",
}
_RETRYABLE = {
    "provider_unavailable", "rate_limited", "connection_timeout", "read_timeout",
    "interrupted_stream", "internal_provider_failure",
}


class ProviderError(Exception):
    def __init__(self, provider: ProviderId, code: ErrorCode, status_code: int | None = None):
        self.problem = ProviderProblem(provider=provider, code=code, message=_MESSAGES[code],
                                       retryable=code in _RETRYABLE, status_code=status_code)
        super().__init__(self.problem.message)


def status_error(provider, status, *, missing_model=False):
    if 300 <= status < 400:
        code = "invalid_configuration"
    elif status == 404:
        code = "model_unavailable" if missing_model else "provider_unavailable"
    else:
        code = {400: "invalid_request", 401: "authentication_failure", 403: "permission_denied",
                402: "quota_restricted", 408: "read_timeout", 413: "limit_exceeded",
                422: "invalid_request", 429: "rate_limited", 502: "provider_unavailable",
                503: "provider_unavailable", 504: "read_timeout"}.get(status, "internal_provider_failure")
    return ProviderError(provider, code, status)
