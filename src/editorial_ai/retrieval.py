from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from .embeddings import EmbeddingProvider, cosine_similarity
from .models import Article, EditorialChunk, Language, SearchHit
from .text import TextProcessor


def load_articles(path: str | Path) -> tuple[Article, ...]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    articles = tuple(Article.model_validate(item) for item in payload)
    identifiers = [article.article_id for article in articles]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("article IDs must be unique")
    return articles


def _chunk_article(article: Article, processor: TextProcessor) -> list[EditorialChunk]:
    analysis = processor.analyze(article.body)
    chunks: list[EditorialChunk] = []
    for index in range(0, len(analysis.sentences), 2):
        text = " ".join(analysis.sentences[index : index + 2])
        chunks.append(
            EditorialChunk(
                chunk_id=f"{article.article_id}#c{index // 2 + 1}",
                article_id=article.article_id,
                language=article.language,
                desk=article.desk,
                title=article.title,
                text=text,
                published_at=article.published_at,
                rights=article.rights,
            )
        )
    return chunks


class VectorIndex:
    def __init__(
        self,
        chunks: Iterable[EditorialChunk],
        processor: TextProcessor,
        embedder: EmbeddingProvider,
    ) -> None:
        self.chunks = tuple(chunks)
        if not self.chunks:
            raise ValueError("at least one editorial chunk is required")
        self.processor = processor
        self.embedder = embedder
        inputs = [self._embedding_text(chunk) for chunk in self.chunks]
        self._vectors = tuple(tuple(vector) for vector in embedder.embed(inputs))

    @classmethod
    def from_articles(
        cls,
        articles: Iterable[Article],
        processor: TextProcessor,
        embedder: EmbeddingProvider,
    ) -> VectorIndex:
        chunks = [chunk for article in articles for chunk in _chunk_article(article, processor)]
        return cls(chunks, processor, embedder)

    def _embedding_text(self, chunk: EditorialChunk) -> str:
        combined = f"{chunk.title}. {chunk.desk}. {chunk.text}"
        return self.processor.analyze(combined).normalized

    def search(
        self,
        query: str,
        *,
        top_k: int = 3,
        language: Language | None = None,
        allowed_rights: frozenset[str] = frozenset({"public", "internal"}),
    ) -> tuple[SearchHit, ...]:
        if not query.strip():
            raise ValueError("query must not be empty")
        if not 1 <= top_k <= 10:
            raise ValueError("top_k must be between 1 and 10")
        normalized_query = self.processor.analyze(query).normalized
        query_vector = self.embedder.embed([normalized_query])[0]
        scores = []
        for chunk, vector in zip(self.chunks, self._vectors, strict=True):
            if chunk.rights not in allowed_rights:
                continue
            if language and chunk.language != language:
                continue
            scores.append((cosine_similarity(query_vector, vector), chunk))
        scores.sort(key=lambda item: (-item[0], item[1].chunk_id))
        return tuple(
            SearchHit(chunk=chunk, score=round(score, 6)) for score, chunk in scores[:top_k]
        )
