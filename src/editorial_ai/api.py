from __future__ import annotations

from fastapi import FastAPI

from .models import AgentResponse, SearchRequest, SearchResponse, SummaryRequest
from .service import EditorialAIService, build_service


def create_app(service: EditorialAIService | None = None) -> FastAPI:
    active_service = service or build_service()
    app = FastAPI(
        title="Editorial AI Quality Workbench",
        version="0.1.0",
        description=(
            "Bilingual retrieval and grounded editorial-answer evaluation over synthetic data."
        ),
    )

    @app.get("/health")
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "articles": len(active_service.articles),
            "embedding_provider": active_service.embedding_provider,
            "text_processor": active_service.text_processor.provider,
        }

    @app.post("/v1/search", response_model=SearchResponse)
    def search(payload: SearchRequest) -> SearchResponse:
        hits = active_service.search(payload.query, top_k=payload.top_k, language=payload.language)
        return SearchResponse(hits=hits, provider=active_service.embedding_provider)

    @app.post("/v1/summarize", response_model=AgentResponse)
    def summarize(payload: SummaryRequest) -> AgentResponse:
        return active_service.summarize(
            payload.question, top_k=payload.top_k, language=payload.language
        )

    return app


app = create_app()
