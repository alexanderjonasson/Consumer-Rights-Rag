# 0009: A public demo with recorded answers

**Status.** Accepted (2026-12-24).

**Context.** Someone who reviews the project should be able to try it without installing anything. Every question to the real app is a paid Claude call, and there is no login or limit that stops a stranger from asking thousands.

**Decision.** `eval/record_demo.py` sends nine questions from the golden set through the real `/ask` code and saves the results in `frontend/src/demo.json`. `vite build --mode demo` builds the same page with those answers, without the question field and the upload. It is a static site with no backend, key or database. The page says that the answers are recorded, and when. The script counts tokens and stops before 0.50 USD; the recordings cost 0.16 USD (2026-12-24) and 0.13 USD twice (2026-12-28, after ADR 0010 and after ADR 0011).

**Two questions show the limits.** The search misses the exception for goods that spoil quickly, and flights are not in the laws. (Earlier recordings missed the 14-day right of withdrawal and delivery within 30 days; ADR 0010 and 0011 fixed those.) The page explains both, so the demo does not look better than the evaluation (ADR 0007 and 0010).

**Alternatives.** Host the real app with a rate limit and a spending cap (visitors can ask anything, but it costs money, needs a server with the 0.5 GB model, and must be watched). A video (nothing to click). A free local model (slower, and not what the project uses).

**Consequences.** The demo costs nothing per visitor and cannot leak a key. It must be recorded again when chunking, retrieval, prompt or model changes, or it shows an older version.
