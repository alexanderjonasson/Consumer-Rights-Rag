from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App configuration, read from environment variables or a local .env file."""

    # extra="ignore": .env may hold keys for later steps without crashing startup
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5437/rag"
    # Starting values from ADR 0004; the evaluation in step 3 compares alternatives.
    chunk_size: int = 1000
    chunk_overlap: int = 200
    max_upload_bytes: int = 10_000_000
    top_k: int = 5
    # Read from ANTHROPIC_API_KEY in .env. Only /ask needs it.
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-opus-5-5"
    anthropic_timeout_seconds: float = 30.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
