# 0004: Fixed-size character chunking with overlap, per page

**Status.** Accepted. 1000/200 beat 500/100 on hit@5 (0.80 vs 0.64), see ADR 0007. One chunk per § (`chunk_by_section`, 2026-12-14: 262 chunks, mean 535 characters) tied at hit@5 (0.80 vs 0.80) and hit@3 moved by one question (0.64 vs 0.60); two questions were gained and two lost. That is noise on 25 questions, so the app keeps fixed-size chunks and § chunking stays an eval config (`--config section`).

**Context.** Laws are too long to embed as one vector, and the model (ADR 0003) truncates input after 512 tokens. Citations must point to an exact page and character range.

**Decision.** `chunk_text` splits each page separately into chunks of a fixed number of characters, where neighbours share `overlap` characters. Starting values: size 1000, overlap 200. Every chunk stores `page`, `start_offset` and `end_offset`, and `text[start_offset:end_offset]` always equals the chunk text. Empty or whitespace-only input gives no chunks; `overlap >= size` is rejected so the loop always ends.

**Alternatives.** Sentence or paragraph splitting (natural boundaries, uneven length). Splitting on the law's own structure, one chunk per § (likely best for law text; a candidate for the step 3 comparison). Semantic chunking with a model (costly, harder to test). Token-based sizes (exact against the 512 limit, but ties the chunker to one tokenizer).

**Consequences.** Simple, deterministic and fully unit-tested, and gives a baseline to measure against. Chunks can cut sentences and paragraphs mid-way; overlap softens this. A chunk never spans two pages, so page tails can be short. Measured on the SFS 2022:260 PDF (2026-12-10): 71 chunks over 19 pages, 58–285 tokens per chunk (mean 220) with the e5 tokenizer, none near the 512 limit.
