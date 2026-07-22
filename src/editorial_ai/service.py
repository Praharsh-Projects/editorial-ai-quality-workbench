from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .agent import EditorialAgent, ToolRegistry
from .embeddings import HashingEmbeddingProvider, OllamaEmbeddingProvider
from .generators import ExtractiveGenerator, OllamaGenerator
from .models import AgentResponse, Article, Language, SearchHit
from .retrieval import VectorIndex, load_articles
from .text import TextProcessor, build_text_processor

PROJECT_ROOT = Path(__file__).parents[2]


@dataclass(frozen=True)
class EditorialAIService:
    articles: tuple[Article, ...]
    index: VectorIndex
    text_processor: TextProcessor
    agent: EditorialAgent

    @property
    def embedding_provider(self) -> str:
        return self.index.embedder.name

    def search(
        self, query: str, *, top_k: int = 3, language: Language | None = None
    ) -> tuple[SearchHit, ...]:
        return self.index.search(query, top_k=top_k, language=language)

    def summarize(
        self, question: str, *, top_k: int = 3, language: Language | None = None
    ) -> AgentResponse:
        return self.agent.run(question, top_k=top_k, language=language)


def build_service(
    *,
    articles_path: str | Path = PROJECT_ROOT / "data" / "articles.json",
    embedding_provider: Literal["hashing", "ollama"] = "hashing",
    generation_provider: Literal["extractive", "ollama"] = "extractive",
    prefer_rust: bool = True,
) -> EditorialAIService:
    articles = load_articles(articles_path)
    processor = build_text_processor(prefer_rust=prefer_rust)
    embedder = (
        OllamaEmbeddingProvider() if embedding_provider == "ollama" else HashingEmbeddingProvider()
    )
    generator = OllamaGenerator() if generation_provider == "ollama" else ExtractiveGenerator()
    index = VectorIndex.from_articles(articles, processor, embedder)
    registry = ToolRegistry(index=index, articles=articles)
    agent = EditorialAgent(registry, generator)
    return EditorialAIService(
        articles=articles,
        index=index,
        text_processor=processor,
        agent=agent,
    )
