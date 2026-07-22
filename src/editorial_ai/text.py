from __future__ import annotations

import json
import os
import re
import subprocess
import unicodedata
from pathlib import Path
from typing import Protocol

from .models import TextAnalysis

NON_WORD = re.compile(r"[^\wåäö]+", re.IGNORECASE | re.UNICODE)
SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+|\n+")


class TextProcessor(Protocol):
    @property
    def provider(self) -> str: ...

    def analyze(self, text: str) -> TextAnalysis: ...


class PythonTextProcessor:
    """Portable fallback that mirrors the Rust core's public contract."""

    @property
    def provider(self) -> str:
        return "python-unicode-fallback"

    def analyze(self, text: str) -> TextAnalysis:
        composed = unicodedata.normalize("NFC", text).strip()
        if not composed:
            raise ValueError("text must not be empty")
        if len(composed) > 100_000:
            raise ValueError("text exceeds the 100000 character limit")
        compatibility = unicodedata.normalize("NFKC", composed).lower()
        normalized = NON_WORD.sub(" ", compatibility).strip()
        sentences = tuple(
            segment.strip() for segment in SENTENCE_BOUNDARY.split(composed) if segment.strip()
        )
        token_count = len(re.findall(r"\b\w+\b", composed, re.UNICODE))
        markers = sum(character in "åäöÅÄÖ" for character in composed)
        return TextAnalysis(
            normalized=normalized,
            sentences=sentences or (composed,),
            token_count=token_count,
            swedish_marker_count=markers,
        )


class RustTextProcessor:
    def __init__(self, executable: str | Path) -> None:
        self.executable = Path(executable)
        if not self.executable.is_file():
            raise FileNotFoundError(f"Rust text core not found: {self.executable}")

    @property
    def provider(self) -> str:
        return "rust-editorial-text-core"

    def analyze(self, text: str) -> TextAnalysis:
        process = subprocess.run(
            [str(self.executable)],
            input=json.dumps({"text": text}),
            text=True,
            capture_output=True,
            timeout=5,
            check=False,
        )
        if process.returncode != 0:
            raise ValueError(process.stderr.strip() or "Rust text core failed")
        return TextAnalysis.model_validate_json(process.stdout)


def default_rust_executable() -> Path:
    configured = os.getenv("EDITORIAL_TEXT_CORE")
    if configured:
        return Path(configured)
    suffix = ".exe" if os.name == "nt" else ""
    return Path(__file__).parents[2] / "target" / "release" / f"editorial-text-core{suffix}"


def build_text_processor(*, prefer_rust: bool = True) -> TextProcessor:
    executable = default_rust_executable()
    if prefer_rust and executable.is_file():
        return RustTextProcessor(executable)
    return PythonTextProcessor()
