"""Async database engine, session factory, and declarative base.

Created in Stage 1 of `Documentation/Implementation/Identity & Auth —
Initial Implementation on fastapi-users.md` (§2, §10 baseline note) —
`app/core/` previously held only `config.py`; there was no engine,
session factory, or `Base` before this.
"""

import ssl
from collections.abc import AsyncGenerator

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()


def runtime_engine(config):
    if config.environment.lower() != "production":
        return create_async_engine(config.database_url, future=True)
    if config.secret_key == "insecure-dev-secret-change-me" or len(config.secret_key.strip()) < 32:
        raise ValueError("Set a unique production SECRET_KEY of at least 32 characters")
    url = make_url(config.database_url)
    if url.drivername not in {"postgres", "postgresql", "postgresql+asyncpg"}:
        raise ValueError("Expected PostgreSQL DATABASE_URL")
    if not url.host or url.host in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Set the hosted DATABASE_URL")
    # asyncpg does not implement libpq's channel_binding option. Never
    # silently discard that requirement or forward unsupported arguments.
    if set(url.query) - {"sslmode"} or url.query.get("sslmode", "verify-full") not in (
        "require", "verify-full"
    ):
        raise ValueError("Expected a PostgreSQL URI with only sslmode=require or verify-full")
    return create_async_engine(
        url.set(drivername="postgresql+asyncpg").difference_update_query(["sslmode"]),
        connect_args={"ssl": ssl.create_default_context(), "timeout": 30},
        pool_pre_ping=True,
    )


engine = runtime_engine(settings)

async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Shared declarative base for every ORM model in the monolith."""


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a request-scoped async session."""
    async with async_session_maker() as session:
        yield session
