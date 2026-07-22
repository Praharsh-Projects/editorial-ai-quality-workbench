from __future__ import annotations

import json
import sys
from pathlib import Path

from editorial_ai import cli


def test_search_cli_outputs_json(service, monkeypatch, capsys) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(cli, "build_service", lambda: service)
    monkeypatch.setattr(
        sys,
        "argv",
        ["editorial-ai", "search", "Nyhamn batterilager", "--language", "sv"],
    )
    cli.main()
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["chunk"]["article_id"] == "nyhamn-battery-trial"


def test_summary_cli_outputs_agent_response(service, monkeypatch, capsys) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(cli, "build_service", lambda: service)
    monkeypatch.setattr(
        sys,
        "argv",
        ["editorial-ai", "summarize", "Vem gjorde segermålet?", "--language", "sv"],
    )
    cli.main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["provider"] == "deterministic-extractive"
    assert payload["citations"]


def test_eval_cli_writes_reports(
    service,
    monkeypatch,
    capsys,
    tmp_path: Path,  # type: ignore[no-untyped-def]
) -> None:
    cases = Path(__file__).parents[1] / "evals" / "cases.json"
    monkeypatch.setattr(cli, "build_service", lambda: service)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "editorial-ai",
            "eval",
            "--cases",
            str(cases),
            "--report-dir",
            str(tmp_path),
        ],
    )
    cli.main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["quality_gate"] == "pass"
    assert (tmp_path / "evaluation.json").is_file()
