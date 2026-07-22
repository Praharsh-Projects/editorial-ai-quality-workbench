from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Sequence
from itertools import pairwise
from typing import Protocol
from urllib import error, request


class EmbeddingProvider(Protocol):
    @property
    def name(self) -> str: ...

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


def _normalise(vector: list[float]) -> list[float]:
    magnitude = math.sqrt(sum(value * value for value in vector))
    if magnitude == 0:
        return vector
    return [value / magnitude for value in vector]


class HashingEmbeddingProvider:
    """Deterministic local vector baseline for tests and offline evaluation.

    This is a feature-hashing embedding, not a neural semantic model. Production-like
    model behavior is exercised separately through the Ollama embedding adapter.
    """

    def __init__(self, dimension: int = 512) -> None:
        if dimension < 64:
            raise ValueError("dimension must be at least 64")
        self.dimension = dimension

    @property
    def name(self) -> str:
        return f"hashing-embedding-{self.dimension}d"

    def _features(self, text: str) -> list[str]:
        tokens = text.lower().split()
        features = [f"word:{token}" for token in tokens]
        features.extend(f"pair:{left}_{right}" for left, right in pairwise(tokens))
        compact = f" {text.lower()} "
        features.extend(f"char:{compact[index : index + 3]}" for index in range(len(compact) - 2))
        return features

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vector = [0.0] * self.dimension
            for feature in self._features(text):
                digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
                index = int.from_bytes(digest[:4], "big") % self.dimension
                sign = 1.0 if digest[4] & 1 else -1.0
                vector[index] += sign
            vectors.append(_normalise(vector))
        return vectors


class OllamaEmbeddingProvider:
    def __init__(
        self,
        model: str = "nomic-embed-text",
        base_url: str = "http://127.0.0.1:11434",
        timeout_seconds: float = 30.0,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    @property
    def name(self) -> str:
        return f"ollama:{self.model}"

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        payload = json.dumps({"model": self.model, "input": list(texts)}).encode("utf-8")
        call = request.Request(
            f"{self.base_url}/api/embed",
            data=payload,
            headers={"content-type": "application/json"},
            method="POST",
        )
        try:
            with request.urlopen(call, timeout=self.timeout_seconds) as response:
                result = json.loads(response.read())
        except (error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Ollama embedding request failed: {exc}") from exc
        embeddings = result.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise RuntimeError("Ollama returned an invalid embeddings payload")
        return [_normalise([float(value) for value in vector]) for vector in embeddings]


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right):
        raise ValueError("embedding dimensions do not match")
    return sum(a * b for a, b in zip(left, right, strict=True))
