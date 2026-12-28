# 0007: Evaluation suite and the chunk size it chose

**Status.** Accepted. ADR 0010 adds held-out questions and newer retrieval numbers, ADR 0011 newer answer numbers. All numbers measured 2026-12-10.

**Context.** Changes to chunking, top-k or prompt must be judged by numbers, not by trying a few questions. The suite must run locally, and the paid part must be optional.

**Decision.** `eval/golden.jsonl` holds 31 consumer-worded questions over the three consolidated laws (riksdagen.se text): 25 answerable, 6 unanswerable. Each answerable question carries a verbatim evidence snippet of at most 100 characters, checked against the law text by a test. A retrieved chunk is a hit if it contains the snippet (whitespace-insensitive), so ground truth does not depend on chunk boundaries. Metrics: hit@k (free); with `--generate`: refusal rate on unanswerable, false refusals, answers without a source (counted as refusals until 2026-12-24; the run below had none), citation correctness (a cited chunk contains the evidence), groundedness by a `claude-haiku-5-5` judge. Results go to `eval/results/`. The eval uses its own database, `rag_eval`.

**Results (e5-small, 20 % overlap, 2026-12-24).** Both the dev machine and GitHub's runner give 0.72 for 1000 characters.

| Chunks | hit@5 | hit@3 |
|---|---|---|
| 1000 characters | 0.72 | 0.52 |
| 500 characters | 0.72 | 0.64 |
| one per § | 0.72 | 0.64 |

Kept: 1000/200, top_k 5, see ADR 0004. One question is 0.04, so CI gates at 0.70 and uploads the per-question results.

**Correction (2026-12-24).** The first results were hit@5 0.80 for 1000 characters and 0.64 for 500 on the dev machine, and 0.72 on GitHub's runner. This record blamed the runner's hardware. That was wrong. Git stores the laws with LF and checked them out with CRLF on Windows. The chunker counts characters, so the borders moved and six questions changed. The Docker image was built from the same Windows files, so it gave the same number. `extract_pages` now turns every line break into LF. `.gitattributes` would only have fixed the files in this repo, not what users upload.

**Answer results (1000/200, k=5, `claude-opus-5-5` effort low, 2026-12-10).** Measured before the correction above and not run again, since it costs money. Refusal on unanswerable 1.00 (6/6). False refusals 0.12 (3/25, all retrieval misses). Citation correctness 0.909 (20/22 answered). Groundedness 0.955 (21/22; the judge flagged one overgeneralized side claim). Tokens: 87 259 in / 8 235 out for answers, 65 783 / 5 500 for the judge, about 0.52 USD at list price for 31 questions.

**Alternatives.** Chunk ids as ground truth (break when chunking changes). Only an LLM judge (costly, less reproducible). Ragas or similar (another dependency for four simple metrics).

**Consequences.** Cheap to rerun after every change. Questions and snippets were written for this project, which risks bias toward the wording of the law; 25 questions give coarse numbers (one question is 4 points).
