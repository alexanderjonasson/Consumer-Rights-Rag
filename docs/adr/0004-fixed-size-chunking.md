# 0004: Fixed-size character chunking with overlap, per page

**Status.** Replaced by ADR 0010 (one chunk per §). `chunk_text` still splits long sections and text without sections. Before that: accepted, but the reason has changed (2026-12-24). 1000/200 was chosen because it beat 500/100 on hit@5 (0.80 vs 0.64). That came from Windows line breaks in the law files (ADR 0007). Measured again, they tie at 0.72, and 500/100 is ahead at hit@3 (0.64 vs 0.52). 1000/200 stays until the sizes are compared on more questions. One chunk per § (`chunk_by_section`, 259 chunks, mean 526 characters) also ties at hit@5 (0.72) and is ahead at hit@3 (0.64 vs 0.52); at hit@5, four questions are gained and four lost. That is noise on 25 questions, so the app keeps fixed-size chunks and § chunking stays an eval config (`--config section`).

**Context.** Laws are too long to embed as one vector, and the model (ADR 0003) truncates input after 512 tokens. Citations must point to an exact page and character range.

**Decision.** `chunk_text` splits each page separately into chunks of a fixed number of characters, where neighbours share `overlap` characters. Starting values: size 1000, overlap 200. Every chunk stores `page`, `start_offset` and `end_offset`, and `text[start_offset:end_offset]` always equals the chunk text. Empty or whitespace-only input gives no chunks; `overlap >= size` is rejected so the loop always ends.

**Alternatives.** Sentence or paragraph splitting (natural boundaries, uneven length). Splitting on the law's own structure, one chunk per § (likely best for law text; a candidate for the step 3 comparison). Semantic chunking with a model (costly, harder to test). Token-based sizes (exact against the 512 limit, but ties the chunker to one tokenizer).

**Consequences.** Simple, deterministic and fully unit-tested, and gives a baseline to measure against. Chunks can cut sentences and paragraphs mid-way; overlap softens this. A chunk never spans two pages, so page tails can be short. Measured on the SFS 2022:260 PDF (2026-12-10): 71 chunks over 19 pages, 58–285 tokens per chunk (mean 220) with the e5 tokenizer, none near the 512 limit.
