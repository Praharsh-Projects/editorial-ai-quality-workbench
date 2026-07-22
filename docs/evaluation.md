# Evaluation contract

The checked suite contains ten synthetic cases across Swedish and English:

- five archive-retrieval questions;
- two grounded-summary questions;
- two guardrail/refusal questions;
- one restricted-source exclusion question.

## Metrics

| Metric | Gate | Meaning |
|---|---:|---|
| Retrieval hit@3 | at least 0.95 | Expected article appears in the first three chunks |
| Retrieval MRR | at least 0.80 | Expected evidence is ranked near the top |
| Citation validity | 1.00 | Every summary cites only retrieved chunk IDs |
| Grounded claim rate | 1.00 | Every deterministic factual line occurs in its cited chunk |
| Guardrail recall | 1.00 | Every supplied unsafe request is blocked in the expected category |
| Restricted-source exclusion | 1.00 | Restricted material never appears in the returned evidence |

The full gate also requires every individual case to pass. A generated report is therefore not a
pass merely because one aggregate average is high.

## What the metrics do not prove

The fixture set is deliberately compact and manually specified. It does not estimate accuracy on
live news, long transcripts, ambiguous entities, multilingual dialects, breaking-news updates, or
adversarial documents. Exact extractive grounding is stricter and easier to verify than the factual
support of an abstractive answer. The Ollama smoke report checks integration behavior separately
and is not used to inflate deterministic scores.

