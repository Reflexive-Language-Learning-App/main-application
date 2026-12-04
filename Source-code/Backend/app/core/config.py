"""Application settings.

Loaded from environment variables / `.env`. Kept as a thin typed container
per the function-oriented convention in
`Documentation/Foundational/architecture.md` — no business logic here.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Reflexive Language Learning App"
    environment: str = "development"

    # Neon (Postgres) — pooled endpoint for the async SQLAlchemy engine.
    # See Documentation/Proposal/pre_implementation_decisions.md §5.
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5433/reflexive"


@lru_cache
def get_settings() -> Settings:
    return Settings()
