# Editorial AI Quality Workbench

Editorial AI Quality Workbench is a bilingual Python and Rust portfolio service for testing
retrieval and grounded answers over a synthetic Swedish/English editorial archive. It combines
vector retrieval, a bounded read-only agent workflow, source-level citations, rights filtering,
guardrails, and regression quality gates.

The repository is intentionally scoped as applied-AI engineering evidence. It is not affiliated
with SVT or another newsroom, uses no real editorial material, and makes no production-deployment
or model-fine-tuning claim.

## What it implements

- FastAPI search and grounded-summary endpoints backed by a versioned synthetic archive.
- A Rust text core for Unicode-safe normalization, sentence segmentation, token counts, and
  preservation checks for Swedish characters.
- A deterministic 512-dimensional feature-hashing embedding baseline for tests and CI.
- An Ollama embedding adapter for live model-backed vector retrieval with `nomic-embed-text`.
- A bounded agent that can call only read-only archive search and metadata tools.
- An extractive generator for reproducible grounding tests and an Ollama chat adapter for live
  Swedish/English answer smoke tests.
- Rights-aware retrieval that excludes restricted chunks before ranking.
- English and Swedish prompt-injection and source-protection guardrails.
- A ten-case regression suite measuring retrieval hit@3, MRR, citation validity, claim grounding,
  guardrail recall, and restricted-source exclusion.
- Python and Rust unit/integration tests, static checks, coverage enforcement, container build, and
  GitHub Actions quality gates.

## Architecture

```mermaid
flowchart LR
  Q["Editorial question"] --> G["Swedish/English guardrails"]
  G --> A["Bounded read-only agent"]
  A --> V["Vector archive search"]
  R["Rust text core"] --> V
  E["Hashing or Ollama embeddings"] --> V
  V --> F["Rights and language filters"]
  F --> S["Extractive or Ollama answer"]
  S --> C["Citation and grounding checks"]
  T["Fixed evaluation cases"] --> A
  C --> M["Versioned quality report"]
```

The model never receives database credentials or unrestricted tools. Restricted material is
filtered before ranking, and the deterministic test generator can only copy retrieved text with
its chunk identifier. See [the architecture notes](docs/architecture.md).

## Quick start

Requirements: Python 3.11 or 3.12, [uv](https://docs.astral.sh/uv/), and stable Rust.

```bash
rustup component add rustfmt clippy
cargo build --workspace --release
uv sync --all-extras --locked
uv run editorial-ai eval --cases evals/cases.json --report-dir reports
```

Search the synthetic archive:

```bash
uv run editorial-ai search --language sv \
  "Hur utvärderas semantisk sökning och källhänvisningar?"
```

Produce a citation-bearing deterministic answer:

```bash
uv run editorial-ai summarize --language sv \
  "Sammanfatta vad Skärgårdsmuseets ljudarkiv innehåller."
```

Start the API:

```bash
uv run uvicorn editorial_ai.api:app --host 0.0.0.0 --port 8000
```

The API exposes `GET /health`, `POST /v1/search`, and `POST /v1/summarize`.

## Live local-model path

The deterministic provider is the release gate because it is repeatable and network-independent;
it is not presented as a neural model. A separate smoke path exercises real local-model adapters:

```bash
ollama pull nomic-embed-text
ollama pull qwen2.5:7b-instruct
uv run python scripts/live_ollama_smoke.py
```

The script records the exact providers, retrieved source IDs, answer citations, latency, and
pass/fail checks in `reports/live_ollama_smoke.json`. This separation prevents a convenient mock
from being reported as LLM evidence.

## Quality gates

Checked locally on 22 July 2026, the deterministic suite passed all 10 cases with 1.000 retrieval
hit@3, MRR, citation validity, grounded-claim rate, guardrail recall, and restricted-source
exclusion. The Python suite passed 28 tests at 95.65% branch-aware coverage, and the Rust suite
passed 8 tests. The committed reports retain the case-level evidence.

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest --cov=editorial_ai --cov-report=term-missing --cov-fail-under=90
uv run editorial-ai eval --cases evals/cases.json --report-dir reports
```

The evaluation contract and threshold rationale are in [docs/evaluation.md](docs/evaluation.md).

The separate Ollama smoke run passed 3 of 3 integration scenarios with
`nomic-embed-text`, `qwen2.5:7b-instruct`, and the Rust text core. Its gate checks expected-source
retrieval, a required answer fragment, citation membership, and refusal state; it does not score
full abstractive entailment. That narrower boundary is intentional and visible in the report.

## Evidence boundaries

- Every article, place, organization, person, event, and operational rule in `data/` is synthetic.
- The hashing provider is a deterministic vector baseline, not a learned semantic model.
- The Ollama path is a checked local smoke test, not a hosted or production deployment.
- The Rust executable is a Unicode text-processing component, not a full NLP model.
- Retrieval quality on ten compact cases does not establish newsroom-scale recall or safety.
- No real confidential data, content-management system, identity provider, or publishing workflow is
  connected.
- No model was trained, fine-tuned, or adapted in this repository.

See [docs/limitations.md](docs/limitations.md) before interpreting the reports.

## Repository map

```text
crates/editorial_text_core/  Rust Unicode normalization and segmentation CLI
src/editorial_ai/            Python service, vector index, agent, API, and evaluation
data/                        Synthetic Swedish/English editorial archive
evals/                       Fixed regression cases
reports/                     Checked deterministic and live-model results
tests/                       Python unit and integration tests
docs/                        Architecture, evaluation, and evidence boundaries
```

## License

MIT. The synthetic dataset is included under the same license.
