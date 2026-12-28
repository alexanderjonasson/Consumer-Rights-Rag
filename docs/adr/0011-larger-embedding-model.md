# 0011: A larger embedding model — multilingual-e5-large

**Status.** Accepted (2026-12-28). Replaces the model in ADR 0003; the reasons for running locally with fastembed still hold.

**Context.** With e5-small the search missed the right passage for 13 of 30 held-out questions (ADR 0010). Two fixes were compared: a larger model from the same family, and adding keyword search.

**Decision.** `intfloat/multilingual-e5-large` (1024 dimensions). It was chosen on the golden set, and the held-out set was then run once.

**Results (hit@5).** Golden: 24/25, e5-small 22/25. Held-out: **27/30**, e5-small 17/30. The right passage came first for 19 of 30 held-out questions, up from 11.

**Answers (golden set, `claude-opus-5-5` effort low, one run 2026-12-28; first run 2026-12-10 in brackets).** Refusal on unanswerable 6/6 (6/6). False refusals 1/25 (3/25), the one retrieval miss. Citation correctness 24/24 (20/22). Groundedness 22/24 (21/22): both flagged answers name financial services, which the passages do not. The chunks and the prompt also changed in between (ADR 0010), so the gain is not from the model alone. Tokens: 61 116 in / 9 219 out for answers, 52 546 / 4 054 for the judge, about 0.44 USD.

**Alternatives.** Keyword search (Postgres full text, Swedish) combined with the vectors by reciprocal rank fusion. On the golden set it lowered hit@5 to 19/25 with e5-small and 21–22/25 with e5-large: people ask in everyday words, and the law uses others. A paid embedding API was not tried, since the project should run for free.

**Consequences.** The model is 2.2 GB instead of 0.5, which makes the Docker image and the first CI run larger. On the dev machine a question takes 38 ms to embed instead of 5. Passages are embedded 4 at a time to keep memory down. Vectors from two models cannot be mixed, so the migration deletes uploaded documents and they must be uploaded again. 30 questions is still a small test.
