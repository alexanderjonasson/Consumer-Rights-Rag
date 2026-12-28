"""Record real answers for the public demo, which never calls Claude itself.

python -m eval.record_demo   # calls Claude once per question (costs money, see MAX_COST)
"""

import json
from datetime import date

import anthropic
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from consumer_rights_rag.config import get_settings
from consumer_rights_rag.embedding import get_embedder
from consumer_rights_rag.generation import ClaudeGenerator
from consumer_rights_rag.main import AskIn, ask, list_documents
from eval.run import EVAL_DATABASE_URL, ROOT, load_laws, prepare_database

OUTPUT = ROOT / "frontend" / "src" / "demo.json"
# USD per token for claude-opus-5-5 (2026-12-24)
INPUT_PRICE, OUTPUT_PRICE = 4 / 1_000_000, 20 / 1_000_000
MAX_COST = 0.50
# More than any call here can cost: 5,000 tokens in and the 4,000 that generation.py allows out
MAX_CALL_COST = 5_000 * INPUT_PRICE + 4_000 * OUTPUT_PRICE

# From golden.jsonl. Not only the ones that work: the search misses the right passage for
# the second last question, and the laws do not cover the last one. The page says so (App.tsx).
QUESTIONS = [
    "Hur länge har jag ångerrätt när jag handlar på nätet?",
    "Från vilken dag räknas ångerfristen när jag köper en vara?",
    "Vem betalar returfrakten om jag ångrar ett köp på nätet?",
    "Hur länge har säljaren ansvar för fel på en vara jag har köpt?",
    "När måste butiken leverera min vara om vi inte har bestämt något datum?",
    "Får jag häva köpet om leveransen är försenad?",
    "Hur mycket får en hantverkare gå över ett ungefärligt pris?",
    "Kan jag ångra ett köp av färsk mat som snabbt blir dålig?",
    "Har jag rätt till ersättning när mitt flyg blir försenat?",
]


def main() -> None:
    settings = get_settings()
    if settings.anthropic_api_key is None:
        raise SystemExit("ANTHROPIC_API_KEY is not set in .env")
    if settings.anthropic_model != "claude-opus-5-5":
        raise SystemExit("The prices above are for claude-opus-5-5")
    # No retries: a retried call could be billed without being counted
    client = anthropic.Anthropic(
        api_key=settings.anthropic_api_key.get_secret_value(), timeout=60, max_retries=0
    )
    generator = ClaudeGenerator(client, settings.anthropic_model)
    embedder = get_embedder()
    prepare_database(EVAL_DATABASE_URL)
    engine = create_engine(EVAL_DATABASE_URL)
    answers = []
    cost = 0.0
    with Session(engine) as session:
        load_laws(
            session,
            embedder,
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        documents = [d.model_dump() for d in list_documents(session)]
        for question in QUESTIONS:
            if cost + MAX_CALL_COST > MAX_COST:
                raise SystemExit(f"Stopped at {cost:.3f} USD, before the {MAX_COST} USD limit")
            result = ask(AskIn(question=question), session, embedder, generator, settings)
            cost = generator.input_tokens * INPUT_PRICE + generator.output_tokens * OUTPUT_PRICE
            answers.append({"question": question, **result.model_dump()})
            print(f"{result.status}, {len(result.citations)} sources, {cost:.3f} USD: {question}")
    engine.dispose()
    recording = {
        "recorded": date.today().isoformat(),
        "model": generator.model,
        "documents": documents,
        "answers": answers,
    }
    OUTPUT.write_text(json.dumps(recording, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
