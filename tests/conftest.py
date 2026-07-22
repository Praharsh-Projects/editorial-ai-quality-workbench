from __future__ import annotations

from pathlib import Path

import pytest

from editorial_ai.service import EditorialAIService, build_service

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def service() -> EditorialAIService:
    return build_service(prefer_rust=False)
