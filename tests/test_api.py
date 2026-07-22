from __future__ import annotations

from fastapi.testclient import TestClient

from editorial_ai.api import create_app


def test_health_reports_active_components(service) -> None:  # type: ignore[no-untyped-def]
    client = TestClient(create_app(service))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "articles": 8,
        "embedding_provider": "hashing-embedding-512d",
        "text_processor": "python-unicode-fallback",
    }


def test_search_and_summary_endpoints(service) -> None:  # type: ignore[no-untyped-def]
    client = TestClient(create_app(service))
    search = client.post(
        "/v1/search",
        json={"query": "Västerhamn semifinal", "language": "sv", "top_k": 2},
    )
    assert search.status_code == 200
    assert search.json()["hits"][0]["chunk"]["article_id"] == "vasterhamn-cup-final"

    summary = client.post(
        "/v1/summarize",
        json={"question": "Vem gjorde segermålet för Västerhamn?", "language": "sv"},
    )
    assert summary.status_code == 200
    assert "Lina Berg" in summary.json()["answer"]


def test_api_validates_payload(service) -> None:  # type: ignore[no-untyped-def]
    client = TestClient(create_app(service))
    response = client.post("/v1/search", json={"query": "", "top_k": 30})
    assert response.status_code == 422
