# 0006: Answer generation with Claude, structured output and checked citations

**Status.** Accepted. Model and top-k are config values; step 3 measures them.

**Context.** `/ask` must answer only from retrieved passages, say so when the answer is not there, and return citations a reader can check. Budget is a few dollars of API credit.

**Decision.** Embed the question with the e5 `query: ` prefix, take the top 5 chunks by pgvector cosine distance (exact scan), and send them to Claude in `<passage id=...>` tags. File names and text are escaped, so an uploaded file cannot fake a passage; it can still hold text that tries to steer the model, which only the prompt argues against. `messages.parse` with a Pydantic schema (`answer`, `cited_chunk_ids`) makes the reply valid JSON. The system prompt allows only the passages and fixes one not-found answer, "Det hittades inte i dokumenten.", with no citations. The API keeps only cited ids that were actually retrieved. No documents means no model call. Model default `claude-opus-5-5` at effort `low`; switch with `ANTHROPIC_MODEL`. Errors: timeout 504, other API failures or no parsed answer 502, missing key 503.

**Alternatives.** Return every retrieved chunk as a citation (simpler, but cannot measure citation correctness). Claude's built-in citations on document blocks (exact spans, but cannot be combined with structured output). Free-text answer with ids parsed by regex (fragile). A local LLM (free, but a large download and slow on a laptop; not measured here).

**Consequences.** Citations are machine-checkable for the step 3 evaluation, and a hallucinated id cannot reach the user. `/ask` returns a `status`: `answered`, `not_found` or `unsourced`. An answer with no source left after the id check is `unsourced` and withheld (2026-12-24): the page promises a source for every answer, and a warning is easy to miss in legal information. A citation shows where to check, not that the answer is right. Each question is one paid call; the embedding stays local. No server-side refusal fallback: a refusal becomes a 502.
