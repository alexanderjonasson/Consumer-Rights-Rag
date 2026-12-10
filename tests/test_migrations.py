from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text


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
