"""Insert missing shared words without overwriting learner-facing data."""
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Vocabulary


async def ensure_words(session: AsyncSession, words: Sequence[dict], source: dict) -> None:
    """Caller owns the transaction and must roll it back on a sense conflict."""
    if not words:
        return
    await session.execute(
        insert(Vocabulary.__table__).on_conflict_do_nothing(index_elements=["id"]),
        [dict(word, source=source) for word in words],
    )
    # Check after the insert so a concurrent importer winning the same ID is
    # checked too. Read columns directly, avoiding stale ORM identity-map data.
    result = await session.execute(
        select(Vocabulary.id, Vocabulary.primary_english_gloss)
        .where(Vocabulary.id.in_([word["id"] for word in words]))
    )
    glosses = dict(result.all())
    for word in words:
        if glosses.get(word["id"]) != word["primary_english_gloss"]:
            raise ValueError(f"review changed sense before reuse: {word['id']}")
