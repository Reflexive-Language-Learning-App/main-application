"""Async database engine, session factory, and declarative base.

Created in Stage 1 of `Documentation/Implementation/Identity & Auth —
Initial Implementation on fastapi-users.md` (§2, §10 baseline note) —
`app/core/` previously held only `config.py`; there was no engine,
session factory, or `Base` before this.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url, future=True)

async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Shared declarative base for every ORM model in the monolith."""


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a request-scoped async session."""
    async with async_session_maker() as session:
        yield session
