# Limitations and next production gates

## Current limits

- The archive has eight synthetic articles and does not model a newsroom's scale, taxonomy,
  retention policy, access-control system, or legal restrictions.
- Feature hashing captures lexical similarity and some character overlap. It is not a learned
  semantic representation. Ollama embeddings are exercised separately and need a much larger,
  human-reviewed benchmark before selection.
- The sentence segmenter intentionally uses transparent punctuation rules. Production Swedish text
  would require evaluation of abbreviations, quotations, captions, speaker turns, and malformed
  transcripts.
- The local LLM adapter does not prove factual consistency, stable latency, load behavior, or safe
  operation under model upgrades.
- Regex guardrails are defense in depth, not a complete prompt-injection or privacy control.

## Required before production use

1. Replace synthetic content with a governed, access-controlled evaluation sample approved by
   editorial, legal, privacy, and security stakeholders.
2. Add identity-aware document filters before retrieval and test them independently from the model.
3. Establish Swedish-language relevance labels, inter-rater agreement, and per-desk quality slices.
4. Evaluate abstractive claims with human review and source entailment, not citation syntax alone.
5. Add red-team cases, deletion tests, model and prompt registries, latency/cost budgets, drift
   alerts, incident response, and rollback procedures.
6. Require an authenticated editor to approve any content that could enter a publishing workflow.

