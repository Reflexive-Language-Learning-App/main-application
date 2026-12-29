"""Content's public read interface onto vocabulary.

Other modules call these functions and get plain data back. They never import
`content.models` or join the `vocabulary` table, so Content could later be its
own service.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.content.models import Vocabulary


@dataclass(frozen=True)
class Word:
    id: UUID
    language_code: str
    target_word: str
    reading: str | None
    pos: str
    primary_english_gloss: str
    context_hint: str | None
    accepted_answers: tuple[str, ...]


@dataclass(frozen=True)
class WordRef:
    id: UUID
    frequency_rank: int


async def get_words(session: AsyncSession, ids: Iterable[UUID]) -> dict[UUID, Word]:
    rows = await session.scalars(select(Vocabulary).where(Vocabulary.id.in_(list(ids))))
    return {
        row.id: Word(
            id=row.id, language_code=row.language_code, target_word=row.target_word,
            reading=row.reading, pos=row.pos,
            primary_english_gloss=row.primary_english_gloss, context_hint=row.context_hint,
            accepted_answers=tuple(row.accepted_answers))
        for row in rows
    }


async def list_languages(session: AsyncSession) -> list[str]:
    """Language codes that have vocabulary, in alphabetical order."""
    rows = await session.scalars(
        select(Vocabulary.language_code).distinct().order_by(Vocabulary.language_code))
    return list(rows)


async def list_words(
    session: AsyncSession, language_code: str, *, min_rank: int = 1, limit: int, offset: int = 0
) -> list[WordRef]:
    """Words of one language with `frequency_rank >= min_rank`, most common first."""
    rows = await session.execute(
        select(Vocabulary.id, Vocabulary.frequency_rank)
        .where(Vocabulary.language_code == language_code,
               Vocabulary.frequency_rank >= min_rank,
               Vocabulary.source["ta35"].astext.is_distinct_from("arena_only"))
        .order_by(Vocabulary.frequency_rank, Vocabulary.id)
        .limit(limit).offset(offset))
    return [WordRef(id=row.id, frequency_rank=row.frequency_rank) for row in rows]


async def words_in_language(
    session: AsyncSession, ids: Iterable[UUID], language_code: str
) -> set[UUID]:
    """Which of `ids` belong to `language_code`."""
    rows = await session.scalars(
        select(Vocabulary.id).where(Vocabulary.id.in_(list(ids)),
                                    Vocabulary.language_code == language_code))
    return set(rows)


async def reviewable(session, ids):
    return set(await session.scalars(select(Vocabulary.id).where(
        Vocabulary.id.in_(ids),
        ~Vocabulary.source.has_key("ta35") | Vocabulary.source["ta35"].astext.in_(["active","rank"]))))


async def learning_words(session: AsyncSession, ids: Iterable[UUID]) -> dict[UUID, Word]:
    """Track A can revise a prompt without altering a frozen Arena member or V1 gloss."""
    rows = await session.scalars(select(Vocabulary).where(Vocabulary.id.in_(list(ids))))
    result = {}
    for row in rows:
        card = row.source.get("lesson_card", {})
        result[row.id] = Word(
            row.id, row.language_code, row.target_word, row.reading, row.pos,
            card.get("cue", row.primary_english_gloss),
            card.get("hint", row.context_hint),
            tuple(card.get("answers", row.accepted_answers)),
        )
    return result
