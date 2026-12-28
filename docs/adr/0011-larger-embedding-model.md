# 0011: A larger embedding model — multilingual-e5-large

**Status.** Accepted (2026-12-28). Replaces the model in ADR 0003; the reasons for running locally with fastembed still hold.

**Context.** With e5-small the search missed the right passage for 13 of 30 held-out questions (ADR 0010). Two fixes were compared: a larger model from the same family, and adding keyword search.

**Decision.** `intfloat/multilingual-e5-large` (1024 dimensions). It was chosen on the golden set, and the held-out set was then run once.

**Results (hit@5).** Golden: 24/25, e5-small 22/25. Held-out: **27/30**, e5-small 17/30. The right passage came first for 19 of 30 held-out questions, up from 11.

**Alternatives.** Keyword search (Postgres full text, Swedish) combined with the vectors by reciprocal rank fusion. On the golden set it lowered hit@5 to 19/25 with e5-small and 21–22/25 with e5-large: people ask in everyday words, and the law uses others. A paid embedding API was not tried, since the project should run for free.

**Consequences.** The model is 2.2 GB instead of 0.5, which makes the Docker image and the first CI run larger. On the dev machine a question takes 38 ms to embed instead of 5. Passages are embedded 4 at a time to keep memory down. Vectors from two models cannot be mixed, so the migration deletes uploaded documents and they must be uploaded again. 30 questions is still a small test.
