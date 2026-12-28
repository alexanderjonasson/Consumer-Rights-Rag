# 0010: One chunk per section, and held-out questions

**Status.** Accepted (2026-12-28). The numbers below are with e5-small; ADR 0011 has the newer ones. Replaces the chunking in ADR 0004.

**Context.** A 1000-character chunk held parts of several sections, so a citation could not name one. The last chunk of each law mixed current law with transition rules about old contracts. And the 25 questions behind every choice were also the ones that gave the score.

**Decision.** `chunk_by_section` is the default. Each chunk stores its chapter and section ("2 kap. 10 §"), which the page shows and the prompt includes. Headings join the section they name. Transition rules get their own chunks, labelled with the amending act, and the prompt says when to use them. They stay searchable, since "which law applies to my purchase from 2021?" is a fair question. If a chapter heading is missed, the label leaves the chapter out rather than naming the wrong one. `eval/heldout.jsonl` has 30 new questions about other passages. They were committed before the change and have not been used to choose anything.

**Results (hit@5, k=5).** Golden set: 0.72 before, 0.88 after. Held-out: 0.50 before (15/30), 0.57 after (17/30). Part of the gain comes from a bug fix: a reference at the start of a line ("12 § (ångerfrist)") was read as a new section, which cut 2 kap. 10 § in two. Two more questions of 30 is within the noise, so the reason to switch is the exact citations, not the score. Adding the name of the law to the embedded text gave the same hit@5 on the golden set and was left out.

**Alternatives.** Fixed-size chunks labelled with a range of sections (vague citations). Deleting the transition rules (the questions above could not be answered). Tuning on the held-out set (it would stop being held out).

**Consequences.** Held-out is the number to trust: the search misses the passage for almost half of new questions. A larger embedding model or adding keyword search is the next thing to try. Files uploaded before this need a new upload to get section labels. The paid answer metrics are from the old chunks and prompt.
