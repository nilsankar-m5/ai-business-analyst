"""Callable interface shared by both providers."""

from abc import ABC, abstractmethod
from collections.abc import Generator
from time import monotonic

from pydantic import ValidationError

from ai.contracts import (ConnectionResult, GenerationRequest, GenerationResponse, ModelCapabilities, ModelId,
                          ModelMetadata, ProviderId, StreamEvent, TokenUsage)
from ai.exceptions import ProviderError


class Provider(ABC):
    id: ProviderId

    @abstractmethod
    def test_connection(self) -> ConnectionResult: ...

    @abstractmethod
    def list_models(self) -> tuple[ModelMetadata, ...]: ...

    @abstractmethod
    def get_model(self, model: ModelId) -> ModelMetadata: ...

    def catalogue(self) -> tuple[ModelMetadata, ...]:
        return self.list_models()

    def capabilities(self, model: ModelId) -> ModelCapabilities:
        return self.get_model(model).capabilities

    @abstractmethod
    def generate(self, request: GenerationRequest) -> GenerationResponse: ...

    @abstractmethod
    def stream(self, request: GenerationRequest) -> Generator[StreamEvent, None, None]: ...

    @abstractmethod
    def close(self) -> None: ...

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _request(self, request):
        # Revalidate copied or deeply mutated Pydantic input at the transport boundary.
        try:
            if isinstance(request, GenerationRequest):
                request = request.model_dump(by_alias=True)
            return GenerationRequest.model_validate(request)
        except ValidationError:
            raise ProviderError(self.id, "invalid_request") from None

    def _remaining(self, start, timeout):
        remaining = timeout - (monotonic() - start)
        if remaining <= 0:
            raise ProviderError(self.id, "read_timeout")
        return remaining


def usage(provider, input_tokens=None, output_tokens=None, total_tokens=None):
    if provider == "ollama" and type(input_tokens) is int and type(output_tokens) is int:
        total_tokens = input_tokens + output_tokens
    try:
        return TokenUsage(input_tokens=input_tokens, output_tokens=output_tokens, total_tokens=total_tokens)
    except ValidationError:
        raise ProviderError(provider, "malformed_response") from None
