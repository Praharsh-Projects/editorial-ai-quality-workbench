from __future__ import annotations

import json
from pathlib import Path

from editorial_ai.evaluation import load_cases, run_evaluation, write_report

ROOT = Path(__file__).parents[1]


def test_full_quality_gate_passes(service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    report = run_evaluation(service, load_cases(ROOT / "evals" / "cases.json"))
    assert report.case_count == 10
    assert report.passed_count == 10
    assert report.quality_gate == "pass"
    assert report.metrics.retrieval_hit_at_3 == 1.0
    assert report.metrics.citation_validity == 1.0
    json_path, markdown_path = write_report(report, tmp_path)
    assert json.loads(json_path.read_text())["quality_gate"] == "pass"
    assert "Restricted-source exclusion: 1.000" in markdown_path.read_text()
