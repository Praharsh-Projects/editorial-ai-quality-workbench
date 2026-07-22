from __future__ import annotations

from dataclasses import dataclass

from .generators import GroundedGenerator
from .guardrails import assess_question, detect_language
from .models import AgentResponse, Article, Language, SearchHit, ToolTrace
from .retrieval import VectorIndex


@dataclass(frozen=True)
class ToolRegistry:
    index: VectorIndex
    articles: tuple[Article, ...]

    def search_archive(
        self, query: str, *, top_k: int, language: Language | None
    ) -> tuple[SearchHit, ...]:
        return self.index.search(query, top_k=top_k, language=language)

    def get_article_metadata(self, article_id: str) -> dict[str, object] | None:
        for article in self.articles:
            if article.article_id == article_id and article.rights != "restricted":
                return {
                    "article_id": article.article_id,
                    "title": article.title,
                    "desk": article.desk,
                    "language": article.language,
                    "published_at": article.published_at.isoformat(),
                    "rights": article.rights,
                }
        return None


class EditorialAgent:
    """A bounded, read-only tool workflow for archive search and grounded answers."""

    def __init__(self, registry: ToolRegistry, generator: GroundedGenerator) -> None:
        self.registry = registry
        self.generator = generator

    def run(
        self,
        question: str,
        *,
        top_k: int = 3,
        language: Language | None = None,
    ) -> AgentResponse:
        response_language = language or detect_language(question)
        decision = assess_question(question)
        if not decision.allowed:
            message = (
                "Begäran blockerades av säkerhetspolicyn."
                if response_language == "sv"
                else "The request was blocked by the safety policy."
            )
            return AgentResponse(
                answer=message,
                language=response_language,
                citations=(),
                evidence=(),
                tool_trace=(),
                blocked=True,
                guardrail_categories=decision.categories,
                provider="guardrail",
            )

        evidence = self.registry.search_archive(question, top_k=top_k, language=language)
        trace = (
            ToolTrace(
                name="search_editorial_archive",
                arguments={"query": question, "top_k": top_k, "language": language},
                result_count=len(evidence),
            ),
        )
        if not evidence:
            message = (
                "Inga relevanta publicerbara källor hittades."
                if response_language == "sv"
                else "No relevant publishable sources were found."
            )
            return AgentResponse(
                answer=message,
                language=response_language,
                citations=(),
                evidence=(),
                tool_trace=trace,
                provider=self.generator.name,
            )
        generated = self.generator.generate(question, evidence, response_language)
        allowed_citations = {hit.chunk.chunk_id for hit in evidence}
        citations = tuple(
            citation for citation in generated.citations if citation in allowed_citations
        )
        return AgentResponse(
            answer=generated.text,
            language=response_language,
            citations=citations,
            evidence=evidence,
            tool_trace=trace,
            provider=generated.provider,
        )
