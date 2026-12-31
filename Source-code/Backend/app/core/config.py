"""Application settings.

Loaded from environment variables / `.env`. Kept as a thin typed container
per the function-oriented convention in
`Documentation/Foundational/architecture.md` — no business logic here.
"""

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, model_validator

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    arena_force_v1: bool = False
    app_name: str = "Reflexive Language Learning App"
    environment: str = "development"

    # Base URL of the frontend SPA (no trailing slash). Used by
    # `identity/email.py` to build clickable verification and password-reset
    # links (`/auth/verify-email?token=...`, `/auth/reset-password?token=...`).
    frontend_url: str = "http://localhost:5173"

    # Neon (Postgres) — pooled endpoint for the async SQLAlchemy engine.
    # See Documentation/Proposal/pre_implementation_decisions.md §5.
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5433/reflexive"

    # Dedicated local pytest database. Alembic still uses database_url.
    test_database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5433/arena_test"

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

    # Stage 4 + 5 (identity/email.py, open item #8): SMTP delivery for the
    # verification and password-reset emails. Left unset by default on
    # purpose — local dev and the test suite never set these, which is
    # what keeps `on_after_request_verify` / `on_after_forgot_password`
    # falling back to each stage's original console-log stand-in
    # (identity/email.py's own docstring) instead of needing a real mail
    # server to run. Gmail requires a 16-character App Password
    # here (Google Account > Security > 2-Step Verification > App
    # Passwords), not the normal account password; SMTP AUTH with the
    # latter is rejected outright.
    email_provider: Literal["smtp", "resend"] = "smtp"
    resend_api_key: SecretStr = SecretStr("")
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_pass: str = ""
    email_from: str = ""

    @model_validator(mode="after")
    def validate_resend(self):
        if self.email_provider == "resend" and not (
            self.resend_api_key.get_secret_value().strip() and self.email_from.strip()
        ):
            raise ValueError("Resend requires RESEND_API_KEY and EMAIL_FROM")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
