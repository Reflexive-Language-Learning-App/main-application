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

    # Signs the (currently unused) reset-password / email-verification JWTs
    # that `fastapi_users.manager.BaseUserManager` requires at class-definition
    # time — those flows aren't wired until Stage 4/5, but the attribute is
    # mandatory regardless. Session auth itself (Stage 1) does not depend on
    # this value: tokens are opaque and DB-backed (§3), not JWTs.
    # MUST be overridden via env var outside local development.
    secret_key: str = "insecure-dev-secret-change-me"

    # Stage 2 (Identity & Auth Implementation doc, §2 of the Build Ladder
    # table, §8 "CSRF origin-allowlist"). The *only* list of origins allowed
    # to (a) read cross-origin responses with credentials (CORSMiddleware,
    # app/main.py) and (b) send unsafe-method requests at all
    # (OriginAllowlistMiddleware, app/core/csrf.py). Originally load-bearing
    # because the session was a `SameSite=None` cookie; §12 (2026-12-10)
    # moved the session to a `Bearer` header instead, so this allowlist is
    # now defense-in-depth for mutating requests generally, not the one
    # thing stopping a forged cookie-riding request.
    # Pydantic-settings parses this from a JSON array string when set via
    # env (e.g. CORS_ALLOWED_ORIGINS='["https://app.example.com"]');
    # the default below covers local Vite dev only.
    cors_allowed_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
