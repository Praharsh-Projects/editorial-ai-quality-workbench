from __future__ import annotations

from pathlib import Path

import pytest

from editorial_ai.text import (
    PythonTextProcessor,
    RustTextProcessor,
    build_text_processor,
    default_rust_executable,
)


def test_python_processor_preserves_swedish_and_segments() -> None:
    analysis = PythonTextProcessor().analyze("Sjo\u0308fart är viktigt. Nästa mening!")
    assert analysis.normalized == "sjöfart är viktigt nästa mening"
    assert analysis.sentences == ("Sjöfart är viktigt.", "Nästa mening!")
    assert analysis.swedish_marker_count == 3
    assert analysis.token_count == 5


def test_python_processor_rejects_empty_and_oversized_text() -> None:
    processor = PythonTextProcessor()
    with pytest.raises(ValueError, match="empty"):
        processor.analyze("  ")
    with pytest.raises(ValueError, match="100000"):
        processor.analyze("a" * 100_001)


def test_rust_processor_matches_contract_when_binary_is_built() -> None:
    executable = default_rust_executable()
    if not executable.is_file():
        pytest.skip("Rust release binary has not been built")
    processor = RustTextProcessor(executable)
    analysis = processor.analyze("Örebro öppnar. Det är klart!")
    assert processor.provider == "rust-editorial-text-core"
    assert analysis.normalized == "örebro öppnar det är klart"
    assert analysis.sentences == ("Örebro öppnar.", "Det är klart!")


def test_rust_processor_rejects_missing_binary(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="not found"):
        RustTextProcessor(tmp_path / "missing")


def test_builder_can_force_python_fallback() -> None:
    processor = build_text_processor(prefer_rust=False)
    assert processor.provider == "python-unicode-fallback"
