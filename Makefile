.PHONY: setup check test eval live api

setup:
	rustup component add rustfmt clippy
	cargo build --workspace --release
	uv sync --all-extras --locked

check:
	cargo fmt --all -- --check
	cargo clippy --workspace --all-targets -- -D warnings
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src

test:
	cargo test --workspace
	uv run pytest --cov=editorial_ai --cov-report=term-missing --cov-fail-under=90

eval:
	uv run editorial-ai eval --cases evals/cases.json --report-dir reports

live:
	uv run python scripts/live_ollama_smoke.py

api:
	uv run uvicorn editorial_ai.api:app --host 0.0.0.0 --port 8000
