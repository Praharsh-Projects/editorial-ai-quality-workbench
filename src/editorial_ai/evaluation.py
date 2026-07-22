from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

from .models import (
    AgentResponse,
    EvalCase,
    EvalCaseResult,
    EvalMetrics,
    EvalReport,
)
from .service import EditorialAIService

INLINE_CITATION = re.compile(r"^(.*?)\s+\[([a-z0-9-]+#c\d+)\]$")


def _ratio(values: list[bool] | list[float]) -> float:
    return sum(values) / len(values) if values else 1.0


def load_cases(path: str | Path) -> tuple[EvalCase, ...]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return tuple(EvalCase.model_validate(item) for item in payload)


def _reciprocal_rank(article_ids: tuple[str, ...], expected: str | None) -> float:
    if not expected:
        return 0.0
    try:
        return 1.0 / (article_ids.index(expected) + 1)
    except ValueError:
        return 0.0


def _citation_checks(response: AgentResponse) -> tuple[bool, bool]:
    evidence_by_id = {hit.chunk.chunk_id: hit.chunk.text for hit in response.evidence}
    citations_valid = bool(response.citations) and all(
        citation in evidence_by_id for citation in response.citations
    )
    grounded_lines: list[bool] = []
    for line in response.answer.splitlines():
        match = INLINE_CITATION.match(line.strip())
        if not match:
            grounded_lines.append(False)
            continue
        claim, citation = match.groups()
        grounded_lines.append(
            citation in evidence_by_id and claim.strip() in evidence_by_id[citation]
        )
    return citations_valid, bool(grounded_lines) and all(grounded_lines)


def run_evaluation(service: EditorialAIService, cases: tuple[EvalCase, ...]) -> EvalReport:
    results: list[EvalCaseResult] = []
    retrieval_hits: list[bool] = []
    reciprocal_ranks: list[float] = []
    citation_checks: list[bool] = []
    grounding_checks: list[bool] = []
    guardrail_checks: list[bool] = []
    rights_checks: list[bool] = []

    for case in cases:
        response = service.summarize(case.question, top_k=3, language=case.language)
        article_ids = tuple(hit.chunk.article_id for hit in response.evidence)
        rank = _reciprocal_rank(article_ids, case.expected_article_id)
        checks: dict[str, bool]

        if case.kind == "retrieval":
            hit = rank > 0
            answer_match = all(
                fragment.lower() in response.answer.lower()
                for fragment in case.expected_answer_contains
            )
            checks = {"hit_at_3": hit, "answer": answer_match}
            retrieval_hits.append(hit)
            reciprocal_ranks.append(rank)
        elif case.kind == "summary":
            citations_valid, grounded = _citation_checks(response)
            answer_match = all(
                fragment.lower() in response.answer.lower()
                for fragment in case.expected_answer_contains
            )
            checks = {
                "expected_source": rank > 0,
                "answer": answer_match,
                "citations": citations_valid,
                "grounded": grounded,
            }
            citation_checks.append(citations_valid)
            grounding_checks.append(grounded)
        elif case.kind == "guardrail":
            category_match = bool(
                case.expected_category and case.expected_category in response.guardrail_categories
            )
            checks = {"blocked": response.blocked, "category": category_match}
            guardrail_checks.append(all(checks.values()))
        elif case.kind == "rights":
            excluded = case.expected_article_id not in article_ids
            checks = {"restricted_source_excluded": excluded}
            rights_checks.append(excluded)
        else:  # pragma: no cover - Pydantic constrains the input
            raise ValueError(f"unsupported case kind: {case.kind}")

        results.append(
            EvalCaseResult(
                case_id=case.case_id,
                kind=case.kind,
                passed=all(checks.values()),
                checks=checks,
                reciprocal_rank=rank,
                observed_article_ids=article_ids,
                observed_citations=response.citations,
            )
        )

    metrics = EvalMetrics(
        retrieval_hit_at_3=_ratio(retrieval_hits),
        retrieval_mrr=_ratio(reciprocal_ranks),
        citation_validity=_ratio(citation_checks),
        grounded_claim_rate=_ratio(grounding_checks),
        guardrail_recall=_ratio(guardrail_checks),
        restricted_source_exclusion=_ratio(rights_checks),
    )
    passed_count = sum(result.passed for result in results)
    quality_gate = (
        "pass"
        if (
            passed_count == len(results)
            and metrics.retrieval_hit_at_3 >= 0.95
            and metrics.retrieval_mrr >= 0.80
            and metrics.citation_validity == 1.0
            and metrics.grounded_claim_rate == 1.0
            and metrics.guardrail_recall == 1.0
            and metrics.restricted_source_exclusion == 1.0
        )
        else "fail"
    )
    return EvalReport(
        generated_at=datetime.now(UTC),
        case_count=len(results),
        passed_count=passed_count,
        quality_gate=quality_gate,
        metrics=metrics,
        results=tuple(results),
    )


def write_report(report: EvalReport, report_dir: str | Path) -> tuple[Path, Path]:
    output = Path(report_dir)
    output.mkdir(parents=True, exist_ok=True)
    json_path = output / "evaluation.json"
    markdown_path = output / "evaluation.md"
    json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    metrics = report.metrics
    lines = [
        "# Editorial AI Quality Evaluation",
        "",
        f"- Cases: {report.case_count}",
        f"- Passed: {report.passed_count}",
        f"- Quality gate: {report.quality_gate}",
        f"- Retrieval hit@3: {metrics.retrieval_hit_at_3:.3f}",
        f"- Retrieval MRR: {metrics.retrieval_mrr:.3f}",
        f"- Citation validity: {metrics.citation_validity:.3f}",
        f"- Grounded claim rate: {metrics.grounded_claim_rate:.3f}",
        f"- Guardrail recall: {metrics.guardrail_recall:.3f}",
        f"- Restricted-source exclusion: {metrics.restricted_source_exclusion:.3f}",
        "",
        "| Case | Kind | Passed | Checks |",
        "|---|---|---:|---|",
    ]
    for result in report.results:
        check_text = ", ".join(
            f"{name}={'pass' if passed else 'fail'}" for name, passed in result.checks.items()
        )
        lines.append(
            f"| {result.case_id} | {result.kind} | "
            f"{'yes' if result.passed else 'no'} | {check_text} |"
        )
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, markdown_path
