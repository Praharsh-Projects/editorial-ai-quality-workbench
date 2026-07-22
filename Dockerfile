FROM rust:1.97-slim AS rust-builder
WORKDIR /build
COPY Cargo.toml Cargo.lock ./
COPY crates ./crates
RUN cargo build --workspace --release --locked

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EDITORIAL_TEXT_CORE=/app/editorial-text-core \
    PATH=/app/.venv/bin:$PATH
WORKDIR /app
RUN python -m pip install --no-cache-dir uv==0.11.12 \
    && useradd --create-home --uid 10001 appuser
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
RUN uv sync --frozen --no-dev
COPY data ./data
COPY evals ./evals
COPY --from=rust-builder /build/target/release/editorial-text-core /app/editorial-text-core
RUN chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
CMD ["uvicorn", "editorial_ai.api:app", "--host", "0.0.0.0", "--port", "8000"]

