"""TA-2 §4.3 — the `Immersion` interface onto per-learner state.

Other modules (and, later, TA-3's endpoints) call only these
functions; nothing outside this file touches `user_word_progress`,
`review_logs`, or `user_language_state` directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.content.models import Vocabulary
from app.modules.immersion.progress.models import (
    ReviewLogEntry,
    UserLanguageState,
    UserWordProgress,
)
from app.modules.immersion.scheduling.queue import DueWord, FreshWord
from app.modules.immersion.scheduling.review import CardState, Rating


@dataclass(frozen=True)
class LanguageState:
    user_id: UUID
    language_code: str
    placement_rank: int
    focus_track: str | None


async def get_due_words(
    session: AsyncSession,
    user_id: UUID,
    language_code: str,
    now: datetime,
    limit: int,
) -> list[DueWord]:
    """Rows with `due <= now`, earliest first, up to `limit`."""
    stmt = (
        select(UserWordProgress.word_id, UserWordProgress.due)
        .join(Vocabulary, Vocabulary.id == UserWordProgress.word_id)
        .where(
            UserWordProgress.user_id == user_id,
            Vocabulary.language_code == language_code,
            UserWordProgress.due <= now,
        )
        .order_by(UserWordProgress.due.asc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).all()
    return [DueWord(word_id=row.word_id, due=row.due) for row in rows]


async def get_fresh_words(
    session: AsyncSession,
    user_id: UUID,
    language_code: str,
    limit: int,
) -> list[FreshWord]:
    """Words in `language_code` with **no** progress row for `user_id`
    and `frequency_rank >= placement_rank`, lowest rank first, up to
    `limit`."""
    state = await get_language_state(session, user_id, language_code)
    seen = select(UserWordProgress.word_id).where(UserWordProgress.user_id == user_id)
    stmt = (
        select(Vocabulary.id, Vocabulary.frequency_rank)
        .where(
            Vocabulary.language_code == language_code,
            Vocabulary.frequency_rank >= state.placement_rank,
            ~Vocabulary.id.in_(seen),
        )
        .order_by(Vocabulary.frequency_rank.asc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).all()
    return [FreshWord(word_id=row.id, frequency_rank=row.frequency_rank) for row in rows]


async def save_review(
    session: AsyncSession,
    user_id: UUID,
    word_id: UUID,
    card: CardState,
    rating: Rating,
    reviewed_at: datetime,
    *,
    answer_id: UUID | None = None,
    response_ms: int | None = None,
    fast: bool = False,
) -> None:
    """Upserts the progress row from `card` and appends a `review_logs`
    row, in one transaction."""
    progress_fields = dict(
        state=card.state,
        step=card.step,
        stability=card.stability,
        difficulty=card.difficulty,
        due=card.due,
        last_review=card.last_review,
    )
    upsert = insert(UserWordProgress).values(
        id=uuid4(), user_id=user_id, word_id=word_id, **progress_fields
    )
    upsert = upsert.on_conflict_do_update(
        index_elements=["user_id", "word_id"],
        # `on_conflict_do_update`'s `set_` is a plain SET clause, not an
        # ORM flush — the column-level `onupdate=func.now()` on
        # `UserWordProgress.updated_at` is not applied here, so it has
        # to be listed explicitly to actually bump on conflict.
        set_={**progress_fields, "updated_at": func.now()},
    )
    await session.execute(upsert)
    session.add(
        ReviewLogEntry(
            user_id=user_id,
            word_id=word_id,
            rating=int(rating),
            reviewed_at=reviewed_at,
            answer_id=answer_id,
            response_ms=response_ms,
            fast=fast,
        )
    )
    await session.commit()


async def get_language_state(
    session: AsyncSession, user_id: UUID, language_code: str
) -> LanguageState:
    """Returns the row, creating the default (`placement_rank = 1`,
    `focus_track = None`) on first read."""
    row = await session.get(UserLanguageState, (user_id, language_code))
    if row is None:
        row = UserLanguageState(
            user_id=user_id, language_code=language_code, placement_rank=1, focus_track=None
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
    return LanguageState(
        user_id=row.user_id,
        language_code=row.language_code,
        placement_rank=row.placement_rank,
        focus_track=row.focus_track,
    )


async def set_language_state(
    session: AsyncSession,
    user_id: UUID,
    language_code: str,
    *,
    placement_rank: int | None = None,
    focus_track: str | None = None,
) -> LanguageState:
    row = await session.get(UserLanguageState, (user_id, language_code))
    if row is None:
        row = UserLanguageState(
            user_id=user_id,
            language_code=language_code,
            placement_rank=placement_rank if placement_rank is not None else 1,
            focus_track=focus_track,
        )
        session.add(row)
    else:
        if placement_rank is not None:
            row.placement_rank = placement_rank
        if focus_track is not None:
            row.focus_track = focus_track
    await session.commit()
    await session.refresh(row)
    return LanguageState(
        user_id=row.user_id,
        language_code=row.language_code,
        placement_rank=row.placement_rank,
        focus_track=row.focus_track,
    )


async def lock_user(session: AsyncSession, user_id: UUID) -> None:
    """Serialises one learner's answers until the next commit or rollback."""
    await session.execute(select(func.pg_advisory_xact_lock(func.hashtext(str(user_id)))))


async def get_card(session: AsyncSession, user_id: UUID, word_id: UUID) -> CardState | None:
    row = await session.scalar(
        select(UserWordProgress)
        .where(UserWordProgress.user_id == user_id, UserWordProgress.word_id == word_id)
        .execution_options(populate_existing=True)
    )
    if row is None:
        return None
    return CardState(state=row.state, step=row.step, stability=row.stability,
                     difficulty=row.difficulty, due=row.due, last_review=row.last_review)


async def get_review_by_answer(session: AsyncSession, answer_id: UUID) -> ReviewLogEntry | None:
    return await session.scalar(
        select(ReviewLogEntry).where(ReviewLogEntry.answer_id == answer_id))


async def get_answer_history(
    session: AsyncSession, user_id: UUID, language_code: str, *, window: int
) -> tuple[list[bool], list[int]]:
    """Newest first: `fast` flags of the last answers, and recent correct response times."""
    base = (
        select(ReviewLogEntry.fast, ReviewLogEntry.response_ms)
        .join(Vocabulary, Vocabulary.id == ReviewLogEntry.word_id)
        .where(ReviewLogEntry.user_id == user_id, Vocabulary.language_code == language_code)
        .order_by(ReviewLogEntry.id.desc())
        .limit(window)
    )
    flags = [row.fast for row in (await session.execute(base)).all()]
    correct = base.where(ReviewLogEntry.rating > 1, ReviewLogEntry.response_ms.is_not(None))
    times = [row.response_ms for row in (await session.execute(correct)).all()]
    return flags, times
