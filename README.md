# consumer-rights-rag

[![CI](https://github.com/alexanderjonasson/consumer-rights-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/alexanderjonasson/consumer-rights-rag/actions/workflows/ci.yml)

Ask questions about Swedish consumer law in everyday language and get answers that cite the exact passages they come from. If the answer is not in the documents, the service says so instead of guessing.

Built with Python, FastAPI, PostgreSQL + pgvector, local embeddings and the Claude API, with a React/TypeScript frontend and an evaluation suite that measures search and answer quality.

**[Try the demo](https://consumer-rights-rag.vercel.app/)**: nine questions with recorded answers, so it costs nothing to click around. To ask your own, [run it with Docker](#run-with-docker).

![Asking who pays for return shipping after withdrawing from an online purchase, then opening the law passage the answer cites](docs/media/demo.gif)

*Recorded against the running app with a real Claude answer; the wait for the answer is cut.*

## How it works

1. **Ingest:** upload a PDF or text file. It is split into one chunk per section (§) of the law, labelled with chapter and section, embedded locally with `multilingual-e5-large` and stored in pgvector.
2. **Retrieve:** the question is embedded the same way, and the 5 closest chunks are fetched by cosine distance.
3. **Answer:** Claude gets only those passages and returns JSON with an answer and the ids of the passages it used. Ids it was never shown are dropped, so every citation points at real text.

The frontend shows the answer with numbered sources; click a source to read the law text it came from.

<table>
  <tr>
    <td width="62%"><img src="docs/media/answer.png" alt="An answer followed by its numbered sources, the first one opened to show the law text"></td>
    <td width="38%"><img src="docs/media/mobile.png" alt="The question page on a phone, with three example questions"></td>
  </tr>
</table>

## Evaluation

31 questions written the way a consumer would ask them, over three laws (konsumentköplagen, distansavtalslagen, konsumenttjänstlagen): 25 answerable and 6 about things the laws do not cover. Each answerable question has a short verbatim quote from the law as ground truth, so the score does not depend on how the text is chunked. Another 30 answerable questions are held out: no setting was chosen on them, so they show how the search does on questions it was not tuned for. All rows were measured 2026-12-28. The answer rows come from one run on the first 31 questions:

| Metric | Result |
|---|---|
| **hit@5 on held-out questions** (right passage among the 5 retrieved) | **0.90** (27/30) |
| hit@5 on the questions used for tuning | 0.96 (24/25) |
| Refuses questions outside the laws | 6/6 |
| Wrongly refuses answerable questions | 1/25 |
| Citation correctness (a cited passage holds the expected quote) | 24/24 |
| Groundedness (LLM judge, `claude-haiku-5-5`) | 0.92 (22/24) |

- The first number was 0.80, and it was wrong. Git on Windows gave the laws two-character line breaks, which moved every chunk border, so the same laws scored 0.80 there and 0.72 on GitHub. Line breaks are now made the same when a file is read.
- One chunk per section replaced fixed 1000-character chunks. That raised hit@5 from 0.72 to 0.88 on the tuning questions, but only from 0.50 to 0.57 on the held-out ones. Most of the gain did not carry over, which is why the held-out number comes first.
- A larger embedding model (e5-large instead of e5-small) then raised the held-out number from 0.57 to 0.90. Adding keyword search was tried too and made the results worse on the tuning questions, so it was left out.
- Better search gave better answers: wrong refusals went from 3 to 1 and citation correctness from 20/22 to 24/24 since the first run (2026-12-10). The one left is the question where the search misses the passage: the model declined rather than guessed.
- Groundedness did not improve (21/22 before, 22/24 now). Both flagged answers say that a rule is about financial services. That is true, but it was not in the passages, so the model added it from its own knowledge.
- A full run of 31 questions cost about 0.44 USD. CI runs the free retrieval part on every push and fails if hit@5 on the tuning questions drops below 0.90.

Details and trade-offs: [ADR 0007](docs/adr/0007-evaluation-suite.md), [ADR 0010](docs/adr/0010-section-chunks-and-heldout.md) and [ADR 0011](docs/adr/0011-larger-embedding-model.md). Rerun it:

```bash
uv run python -m eval.run --config section              # retrieval only, free
uv run python -m eval.run --config section --heldout    # the held-out questions, free
uv run python -m eval.run --config section --generate   # also answers and judge (paid)
```

## Run with Docker

Needs Docker. One command starts Postgres and the app, which serves the API and the frontend together:

```bash
cp .env.example .env   # then add your ANTHROPIC_API_KEY
docker compose up --build
```

Open http://localhost:8000 and upload the three `.txt` laws from `data/laws/`. `SFS2022-260.pdf` is the same law as `sfs-2022-260.txt`, kept to try PDF upload; uploading both puts konsumentköplagen in the library twice. Uploading works without a key; asking questions needs one.

## Develop

Needs Docker, [uv](https://docs.astral.sh/uv/) and Node 24.

```bash
docker compose up -d db
uv sync
uv run alembic upgrade head
uv run uvicorn consumer_rights_rag.main:app --port 8000
npm --prefix frontend install && npm --prefix frontend run dev   # http://localhost:5173
```

Checks: `uv run ruff check .`, `uv run mypy src tests eval migrations`, `uv run pytest` (needs the database) and `npm --prefix frontend run test:e2e`.

## Design decisions

Each non-trivial choice has a short record with the alternatives considered:

1. [Python toolchain](docs/adr/0001-python-toolchain.md): uv, ruff, mypy strict, pytest
2. [Postgres and pgvector](docs/adr/0002-postgres-pgvector.md) instead of a separate vector database
3. [Local embedding model](docs/adr/0003-local-embedding-model.md): free, no API calls for search
4. [Fixed-size chunking](docs/adr/0004-fixed-size-chunking.md) with overlap and exact offsets (replaced by 10)
5. [PDF extraction and upload limits](docs/adr/0005-pdf-extraction-and-upload-limits.md)
6. [Answer generation with Claude](docs/adr/0006-answer-generation-with-claude.md): structured output and checked citations
7. [Evaluation suite](docs/adr/0007-evaluation-suite.md) and the chunk size it chose
8. [One container and a CI with no paid calls](docs/adr/0008-single-container-and-ci.md)
9. [A public demo with recorded answers](docs/adr/0009-recorded-public-demo.md), so visitors cost nothing
10. [One chunk per section, and held-out questions](docs/adr/0010-section-chunks-and-heldout.md)
11. [A larger embedding model](docs/adr/0011-larger-embedding-model.md), and why not keyword search

## Limitations

- The search misses the right passage for 3 of the 30 held-out questions.
- The embedding model is 2.2 GB, so the first Docker build or start takes a while.
- 25 and 30 answerable questions give coarse numbers: one question moves a score by 3 to 4 points.
- PDFs keep page headers and line numbers, which hurt search; the evaluation uses the plain-text laws from riksdagen.se.
- Uploads have no authentication. This is a portfolio project, not a hosted service.
- Answers are not legal advice.

## License

[MIT](LICENSE). The law texts in `data/laws/` come from riksdagen.se; Swedish statutes are not protected by copyright (1 kap. 9 § upphovsrättslagen).
