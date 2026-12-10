import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from consumer_rights_rag.config import Settings, get_settings
from consumer_rights_rag.db import get_session
from consumer_rights_rag.embedding import get_embedder
from consumer_rights_rag.generation import GeneratedAnswer, GenerationError, get_generator
from consumer_rights_rag.main import app
from consumer_rights_rag.models import EMBEDDING_DIM
from consumer_rights_rag.retrieval import RetrievedChunk

# Needs the database from docker-compose.yml. rag_test is separate from dev data.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5437/rag_test"
)


@pytest.fixture
def alembic_config() -> Config:
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)
    return config


@pytest.fixture
def test_database_url() -> str:
    return TEST_DATABASE_URL


@pytest.fixture
def db_session(alembic_config: Config) -> Iterator[Session]:
    command.upgrade(alembic_config, "head")
    engine = create_engine(TEST_DATABASE_URL)
    # Empty the tables before (not after) each test, so a failed test leaves data to inspect.
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE documents RESTART IDENTITY CASCADE"))
    with Session(engine) as session:
        yield session
    engine.dispose()


class FakeEmbedder:
    """Stands in for the real model: fast, no download, and records what it was given."""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        self.query_vector = [0.1] * EMBEDDING_DIM

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        return [[0.1] * EMBEDDING_DIM for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return self.query_vector


class FakeGenerator:
    """Stands in for Claude: returns a set answer (or raises) and records what it was sent."""

    def __init__(self) -> None:
        self.answer = GeneratedAnswer(answer="Svar.", cited_chunk_ids=[])
        self.error: GenerationError | None = None
        self.calls: list[tuple[str, list[RetrievedChunk]]] = []

    def generate(self, question: str, passages: list[RetrievedChunk]) -> GeneratedAnswer:
        self.calls.append((question, passages))
        if self.error:
            raise self.error
        return self.answer


@pytest.fixture
def fake_embedder() -> FakeEmbedder:
    return FakeEmbedder()


@pytest.fixture
def fake_generator() -> FakeGenerator:
    return FakeGenerator()


@pytest.fixture
def settings() -> Settings:
    # Small chunks so short test texts still split into several chunks
    return Settings(database_url=TEST_DATABASE_URL, chunk_size=50, chunk_overlap=10)


@pytest.fixture
def client(
    db_session: Session,
    fake_embedder: FakeEmbedder,
    fake_generator: FakeGenerator,
    settings: Settings,
) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: db_session
    app.dependency_overrides[get_embedder] = lambda: fake_embedder
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_generator] = lambda: fake_generator
    yield TestClient(app)
    app.dependency_overrides.clear()
