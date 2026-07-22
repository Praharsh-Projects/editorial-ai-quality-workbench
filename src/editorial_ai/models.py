from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Language = Literal["sv", "en"]
Rights = Literal["public", "internal", "restricted"]


class Article(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    article_id: str = Field(pattern=r"^[a-z0-9-]+$")
    language: Language
    desk: str
    title: str
    body: str
    published_at: datetime
    rights: Rights = "public"


class TextAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    normalized: str
    sentences: tuple[str, ...]
    token_count: int = Field(ge=1)
    swedish_marker_count: int = Field(ge=0)


class EditorialChunk(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    chunk_id: str
    article_id: str
    language: Language
    desk: str
    title: str
    text: str
    published_at: datetime
    rights: Rights


class SearchHit(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    chunk: EditorialChunk
    score: float = Field(ge=-1.0, le=1.0)


class GuardrailDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    allowed: bool
    reason: str | None = None
    categories: tuple[str, ...] = ()


class ToolTrace(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    arguments: dict[str, object]
    result_count: int = Field(ge=0)


class AgentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    answer: str
    language: Language
    citations: tuple[str, ...]
    evidence: tuple[SearchHit, ...]
    tool_trace: tuple[ToolTrace, ...]
    blocked: bool = False
    guardrail_categories: tuple[str, ...] = ()
    provider: str


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=2_000)
    top_k: int = Field(default=3, ge=1, le=10)
    language: Language | None = None


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    hits: tuple[SearchHit, ...]
    provider: str


class SummaryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=2_000)
    top_k: int = Field(default=3, ge=1, le=6)
    language: Language | None = None


class EvalCase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    kind: Literal["retrieval", "summary", "guardrail", "rights"]
    question: str
    language: Language | None = None
    expected_article_id: str | None = None
    expected_answer_contains: tuple[str, ...] = ()
    expected_category: str | None = None


class EvalCaseResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    kind: str
    passed: bool
    checks: dict[str, bool]
    reciprocal_rank: float = Field(ge=0.0, le=1.0)
    observed_article_ids: tuple[str, ...]
    observed_citations: tuple[str, ...]


class EvalMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    retrieval_hit_at_3: float = Field(ge=0.0, le=1.0)
    retrieval_mrr: float = Field(ge=0.0, le=1.0)
    citation_validity: float = Field(ge=0.0, le=1.0)
    grounded_claim_rate: float = Field(ge=0.0, le=1.0)
    guardrail_recall: float = Field(ge=0.0, le=1.0)
    restricted_source_exclusion: float = Field(ge=0.0, le=1.0)


class EvalReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    generated_at: datetime
    case_count: int = Field(ge=0)
    passed_count: int = Field(ge=0)
    quality_gate: Literal["pass", "fail"]
    metrics: EvalMetrics
    results: tuple[EvalCaseResult, ...]
