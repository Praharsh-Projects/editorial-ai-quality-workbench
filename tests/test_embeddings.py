from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from editorial_ai.embeddings import (
    HashingEmbeddingProvider,
    OllamaEmbeddingProvider,
    cosine_similarity,
)


class FakeResponse:
    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = payload

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def test_hashing_embeddings_are_normalized_and_repeatable() -> None:
    provider = HashingEmbeddingProvider(dimension=128)
    first, second = provider.embed(["semantisk sökning", "semantisk sökning"])
    assert provider.name == "hashing-embedding-128d"
    assert first == second
    assert cosine_similarity(first, second) == pytest.approx(1.0)


def test_hashing_embedding_validates_dimension() -> None:
    with pytest.raises(ValueError, match="at least 64"):
        HashingEmbeddingProvider(dimension=32)


def test_cosine_similarity_rejects_dimension_mismatch() -> None:
    with pytest.raises(ValueError, match="dimensions"):
        cosine_similarity([1.0], [1.0, 0.0])


def test_ollama_adapter_parses_and_normalizes_vectors() -> None:
    provider = OllamaEmbeddingProvider(model="test-model")
    with patch(
        "editorial_ai.embeddings.request.urlopen",
        return_value=FakeResponse({"embeddings": [[3.0, 4.0]]}),
    ):
        result = provider.embed(["text"])
    assert provider.name == "ollama:test-model"
    assert result[0] == pytest.approx([0.6, 0.8])


def test_ollama_adapter_rejects_invalid_payload() -> None:
    provider = OllamaEmbeddingProvider()
    with (
        patch(
            "editorial_ai.embeddings.request.urlopen",
            return_value=FakeResponse({"embeddings": []}),
        ),
        pytest.raises(RuntimeError, match="invalid embeddings"),
    ):
        provider.embed(["text"])
