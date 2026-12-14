# consumer-rights-rag

> **Work in progress.** Upload, search, answers with sources, an evaluation suite and a React frontend all work. CI, Docker packaging and a fuller README are next.

Ask questions about Swedish consumer law and get answers that cite the exact passages they come from. If the answer is not in the documents, the service says so instead of guessing.

Built with Python, FastAPI, PostgreSQL + pgvector, local embeddings and the Claude API, plus a React/TypeScript frontend.

## How it works

1. **Ingest:** upload a PDF or text file. It is split into overlapping 1000-character chunks, embedded locally with `multilingual-e5-small` and stored in pgvector.
2. **Retrieve:** the question is embedded the same way and the 5 closest chunks are fetched by cosine distance.
3. **Answer:** Claude gets only those passages and returns JSON with an answer and the ids of the passages it used. Ids it was never shown are dropped, so every citation points at real text.

## Evaluation

31 questions written in everyday language over three laws (konsumentköplagen, distansavtalslagen, konsumenttjänstlagen): 25 answerable, 6 about things the laws do not cover. Measured 2026-12-10 (`python -m eval.run`):

| Metric | Result |
|---|---|
| hit@5 (right passage retrieved) | 0.80 |
| Refuses questions outside the laws | 6/6 |
| Wrongly refuses answerable questions | 3/25 |
| Citation correctness | 0.91 |
| Groundedness (LLM judge) | 0.95 |

1000-character chunks beat 500 (hit@5 0.80 vs 0.64). A full run of 31 questions cost about 0.52 USD. Details and trade-offs are in [ADR 0007](docs/adr/0007-evaluation-suite.md).

## Run locally

Needs Docker, [uv](https://docs.astral.sh/uv/) and Node 24.

```bash
docker compose up -d db
uv sync
uv run alembic upgrade head
cp .env.example .env            # add your ANTHROPIC_API_KEY
uv run uvicorn consumer_rights_rag.main:app --port 8000
npm --prefix frontend install && npm --prefix frontend run dev   # http://localhost:5173
```

Tests: `uv run pytest` (needs the database) and `npm --prefix frontend run test:e2e`.

## Design decisions

Each non-trivial choice has a short record in [docs/adr](docs/adr/), from the toolchain to chunking, embeddings and how answers are generated.

The law texts in `data/laws/` come from riksdagen.se. Swedish statutes are not protected by copyright (1 kap. 9 § upphovsrättslagen).
