# 0007: Evaluation suite and the chunk size it chose

**Status.** Accepted. All numbers measured 2026-12-10.

**Context.** Changes to chunking, top-k or prompt must be judged by numbers, not by trying a few questions. The suite must run locally, and the paid part must be optional.

**Decision.** `eval/golden.jsonl` holds 31 consumer-worded questions over the three consolidated laws (riksdagen.se text): 25 answerable, 6 unanswerable. Each answerable question carries a verbatim evidence snippet of at most 100 characters, checked against the law text by a test. A retrieved chunk is a hit if it contains the snippet (whitespace-insensitive), so ground truth does not depend on chunk boundaries. Metrics: hit@k (free); with `--generate`: refusal rate on unanswerable, false refusals, citation correctness (a cited chunk contains the evidence), groundedness by a `claude-haiku-5-5` judge. Results go to `eval/results/`. The eval uses its own database, `rag_eval`.

**Results (e5-small, 20 % overlap).** hit@5: 1000 chars 0.80, 500 chars 0.64. hit@3: 0.60 and 0.52. Every snippet fits inside some chunk in both settings, so misses are real retrieval misses. Kept: 1000/200, top_k 5. The same code and data give hit@5 0.80 on Windows and in the Linux container on the dev machine, but 0.72 on GitHub's runner (6 questions flip each way; model file and library versions are identical). Scores are so tightly clustered that runner hardware changes the ranking, so CI gates at 0.70 and uploads the per-question results.

**Answer results (1000/200, k=5, `claude-opus-5-5` effort low).** Refusal on unanswerable 1.00 (6/6). False refusals 0.12 (3/25, all retrieval misses). Citation correctness 0.909 (20/22 answered). Groundedness 0.955 (21/22; the judge flagged one overgeneralized side claim). Tokens: 87 259 in / 8 235 out for answers, 65 783 / 5 500 for the judge, about 0.52 USD at list price for 31 questions.

**Alternatives.** Chunk ids as ground truth (break when chunking changes). Only an LLM judge (costly, less reproducible). Ragas or similar (another dependency for four simple metrics).

**Consequences.** Cheap to rerun after every change. Questions and snippets were written for this project, which risks bias toward the wording of the law; 25 questions give coarse numbers (one question is 4 points).
