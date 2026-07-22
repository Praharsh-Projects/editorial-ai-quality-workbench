# Architecture

## Request path

1. The guardrail checks request length, prompt-injection phrases, and attempts to identify protected
   sources or request personal contact data in Swedish or English.
2. The bounded agent calls `search_editorial_archive`; it has no arbitrary SQL, filesystem,
   network, mutation, or publishing tool.
3. The index normalizes the question with the same text contract used for archive chunks, embeds
   it, filters language and rights, and ranks candidates by cosine similarity.
4. The deterministic generator copies retrieved chunks and attaches their stable IDs. The optional
   Ollama generator receives only the filtered evidence and is instructed to cite each factual
   sentence.
5. The response includes retrieved evidence and a tool trace so evaluation and callers can inspect
   what the agent used.

## Python and Rust boundary

`editorial-text-core` accepts one JSON request on standard input and returns one JSON response. It
performs NFC/NFKC Unicode normalization, Swedish-character preservation checks, sentence
segmentation, and word counts. The Python adapter validates that response with Pydantic and applies
a five-second timeout. A Python implementation mirrors the contract for portable fallback tests.

The process boundary is deliberate: malformed input cannot silently change Python objects, and the
Rust component can be benchmarked, fuzzed, or replaced without coupling it to the API framework.

## Retrieval providers

The core index depends on an embedding protocol. CI uses a deterministic dense feature-hashing
baseline, which makes retrieval behavior and regressions reproducible without a model download. A
separate adapter calls Ollama's embedding endpoint. Live-model reports are never substituted for
the deterministic quality gate.

## Security and editorial controls

- Restricted chunks are removed before scores are sorted or returned.
- The agent exposes only read-only tools and includes their arguments and result counts in its
  trace.
- Source IDs accepted from a generator must belong to the retrieved evidence set.
- Synthetic fixtures avoid real names, unpublished material, and personal data.
- The system does not automate publication; a real integration would require authenticated human
  approval, audit retention, deletion controls, and legal/editorial review.

