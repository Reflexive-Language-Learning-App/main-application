"""Content's public read interface onto vocabulary."""

from collections.abc import Iterable
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.content.models import Vocabulary


async def get_words(session: AsyncSession, ids: Iterable[UUID]) -> dict[UUID, Vocabulary]:
    rows = await session.scalars(select(Vocabulary).where(Vocabulary.id.in_(list(ids))))
    return {word.id: word for word in rows}
