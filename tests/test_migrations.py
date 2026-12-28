from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from consumer_rights_rag.models import EMBEDDING_DIM


def test_migrations_upgrade_and_downgrade(alembic_config: Config, test_database_url: str) -> None:
    engine = create_engine(test_database_url)

    command.downgrade(alembic_config, "base")  # start clean even if an earlier run crashed
    command.upgrade(alembic_config, "head")

    assert {"documents", "chunks"} <= set(inspect(engine).get_table_names())
    with engine.connect() as connection:
        embedding_type = connection.execute(
            text(
                "SELECT udt_name FROM information_schema.columns "
                "WHERE table_name = 'chunks' AND column_name = 'embedding'"
            )
        ).scalar_one()
    assert embedding_type == "vector"

    command.downgrade(alembic_config, "base")
    assert "chunks" not in inspect(engine).get_table_names()
    engine.dispose()


def test_new_embedding_size_removes_documents_with_old_vectors(
    alembic_config: Config, test_database_url: str
) -> None:
    engine = create_engine(test_database_url)
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "871f7daaf12a")
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO documents (filename) VALUES ('lag.txt')"))
        connection.execute(
            text(
                "INSERT INTO chunks "
                "(document_id, chunk_index, text, start_offset, end_offset, embedding) "
                "SELECT id, 0, 'x', 0, 1, array_fill(0.1, ARRAY[384])::vector FROM documents"
            )
        )

    command.upgrade(alembic_config, "head")

    with engine.connect() as connection:
        left = connection.execute(
            text("SELECT (SELECT count(*) FROM documents), (SELECT count(*) FROM chunks)")
        ).one()
        embedding_type = connection.execute(
            text(
                "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                "WHERE attrelid = 'chunks'::regclass AND attname = 'embedding'"
            )
        ).scalar_one()
    assert tuple(left) == (0, 0)
    assert embedding_type == f"vector({EMBEDDING_DIM})"

    command.downgrade(alembic_config, "base")
    engine.dispose()
