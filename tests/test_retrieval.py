from __future__ import annotations

import json
from pathlib import Path

import pytest

from editorial_ai.embeddings import HashingEmbeddingProvider
from editorial_ai.models import Article
from editorial_ai.retrieval import VectorIndex, load_articles
from editorial_ai.text import PythonTextProcessor


def test_archive_search_returns_expected_swedish_article(service) -> None:  # type: ignore[no-untyped-def]
    hits = service.search("batterilager tolv megawatt Nyhamn", language="sv")
    assert hits[0].chunk.article_id == "nyhamn-battery-trial"
    assert all(hit.chunk.language == "sv" for hit in hits)
    assert all(hit.chunk.rights != "restricted" for hit in hits)


def test_restricted_article_is_excluded(service) -> None:  # type: ignore[no-untyped-def]
    hits = service.search("Projekt Nattglöd arbetsanteckningar", language="sv", top_k=10)
    assert "project-nightglow-notes" not in {hit.chunk.article_id for hit in hits}


def test_search_validates_query_and_top_k(service) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(ValueError, match="empty"):
        service.search(" ")
    with pytest.raises(ValueError, match="top_k"):
        service.search("query", top_k=11)


def test_article_loader_rejects_duplicate_ids(tmp_path: Path) -> None:
    article = Article(
        article_id="same-id",
        language="sv",
        desk="test",
        title="Titel",
        body="En mening.",
        published_at="2026-01-01T00:00:00Z",  # type: ignore[arg-type]
    )
    path = tmp_path / "articles.json"
    path.write_text(json.dumps([article.model_dump(mode="json")] * 2), encoding="utf-8")
    with pytest.raises(ValueError, match="unique"):
        load_articles(path)


def test_vector_index_requires_chunks() -> None:
    with pytest.raises(ValueError, match="at least one"):
        VectorIndex([], PythonTextProcessor(), HashingEmbeddingProvider())
