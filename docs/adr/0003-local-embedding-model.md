# 0003: Local embedding model — multilingual-e5-small via fastembed

**Status.** Accepted (2026-12-10). The e5-large comparison is deferred: it needs a 1024-dim column and a migration; e5-small reaches hit@5 0.72 (ADR 0007). Smoke test (2026-12-10, 3 everyday questions vs 4 law-style sentences): 384 dims confirmed, model files 487 MB, 7 texts embedded in 0.04 s on CPU. Top hit correct for 1 of 3 questions; the unrelated sentence always ranked last, but all scores fell between 0.75 and 0.86. Too small a test to choose a model on.

**Context.** Documents and questions are in Swedish. Embeddings must be free to compute (no API key, no cost in CI) and run on a laptop CPU.

**Decision.** `intfloat/multilingual-e5-small` (384 dimensions, max 512 input tokens) through `fastembed`, which runs ONNX models without PyTorch. Texts get the prefixes the model was trained with: `passage: ` for chunks, `query: ` for questions. The model sits behind a small `Embedder` interface so it can be swapped.

**Alternatives.** Voyage AI API (better quality, but a key and a paid tier). `multilingual-e5-large` (1024 dims, larger and slower; a candidate to compare in the evaluation). `paraphrase-multilingual-MiniLM-L12-v2` (cuts input at 128 tokens, too short for chunks). `KBLab/sentence-bert-swedish-cased` (Swedish-only, not in fastembed's list). sentence-transformers instead of fastembed (pulls in PyTorch, a much larger install).

**Consequences.** Chunks longer than 512 tokens are silently truncated, so chunk size must be checked in tokens, not only characters. Retrieval quality on Swedish law is unknown until step 3 measures it.
