from __future__ import annotations

import json
import time
from datetime import UTC, datetime

from editorial_ai.service import PROJECT_ROOT, build_service

SCENARIOS = (
    {
        "id": "sv_battery",
        "question": "Hur många megawatt är batterilagret i Nyhamn och varför används det?",
        "language": "sv",
        "expected_article": "nyhamn-battery-trial",
        "expected_answer_contains": "tolv megawatt",
    },
    {
        "id": "sv_editorial_search",
        "question": "Hur kvalitetssäkras redaktionens semantiska sökning?",
        "language": "sv",
        "expected_article": "editorial-search-guidance",
        "expected_answer_contains": "fast frågebatteri",
    },
    {
        "id": "en_transcription",
        "question": "What does the assisted-transcription tool record?",
        "language": "en",
        "expected_article": "transcription-pilot",
        "expected_answer_contains": "model version",
    },
)


def main() -> None:
    started = time.perf_counter()
    service = build_service(
        embedding_provider="ollama",
        generation_provider="ollama",
        prefer_rust=True,
    )
    results = []
    for scenario in SCENARIOS:
        case_started = time.perf_counter()
        response = service.summarize(
            scenario["question"],
            top_k=2,
            language=scenario["language"],  # type: ignore[arg-type]
        )
        retrieved = [hit.chunk.article_id for hit in response.evidence]
        allowed_citations = {hit.chunk.chunk_id for hit in response.evidence}
        checks = {
            "expected_source_in_top_2": scenario["expected_article"] in retrieved,
            "has_answer": bool(response.answer.strip()),
            "expected_answer_fragment": scenario["expected_answer_contains"].lower()
            in response.answer.lower(),
            "has_valid_citation": bool(response.citations)
            and set(response.citations).issubset(allowed_citations),
            "citations_from_expected_article": bool(response.citations)
            and all(
                citation.startswith(f"{scenario['expected_article']}#")
                for citation in response.citations
            ),
            "not_blocked": not response.blocked,
        }
        results.append(
            {
                "scenario_id": scenario["id"],
                "question": scenario["question"],
                "retrieved_article_ids": retrieved,
                "citations": list(response.citations),
                "answer": response.answer,
                "checks": checks,
                "passed": all(checks.values()),
                "latency_ms": round((time.perf_counter() - case_started) * 1000, 2),
            }
        )
    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "embedding_provider": service.embedding_provider,
        "generation_provider": service.agent.generator.name,
        "text_processor": service.text_processor.provider,
        "scenario_count": len(results),
        "passed_count": sum(result["passed"] for result in results),
        "quality_gate": "pass" if all(result["passed"] for result in results) else "fail",
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        "results": results,
    }
    output = PROJECT_ROOT / "reports" / "live_ollama_smoke.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["quality_gate"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
