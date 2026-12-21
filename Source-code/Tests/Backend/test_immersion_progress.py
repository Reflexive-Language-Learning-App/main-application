"""TA-2 §4.4 — per-learner progress, review log, language state.

Real Postgres through the existing `db_session` fixture. `_vocab_rows`
builds ~50 deterministic `vocabulary` rows (Content's `make_word_id`,
the full seed is not needed) and `_load_vocab` inserts them the same
idempotent way `reflex_arena.store.seed` does (`on_conflict_do_nothing`
on `id`), so "re-run the loader" is a real reseed, not a fresh table.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError

from app.modules.content import make_word_id
from app.modules.content.models import Vocabulary
from app.modules.identity.models import User
from app.modules.immersion.progress import queries
from app.modules.immersion.progress.models import (
    ReviewLogEntry,
    UserLanguageState,
    UserWordProgress,
)
from app.modules.immersion.scheduling.review import Rating, new_card, review


def _vocab_rows(n=50, language_code="es"):
    rows = []
    for rank in range(1, n + 1):
        word = f"word{rank:03d}"
        rows.append(dict(
            id=make_word_id(language_code, word, None, "noun.1"),
            language_code=language_code,
            target_word=word,
            reading=None,
            sense_tag="noun.1",
            pos="noun",
            primary_english_gloss=f"gloss-{rank}",
            context_hint=None,
            accepted_answers=[word],
            grapheme_count=len(word),
            effort_units=len(word),
            frequency_rank=rank,
            source={"fixture": "test_immersion_progress"},
        ))
    return rows


async def _load_vocab(session, rows):
    await session.execute(
        pg_insert(Vocabulary.__table__).on_conflict_do_nothing(index_elements=["id"]),
        rows,
    )
    await session.commit()


async def _make_user(session, email=None):
    user = User(
        email=email or f"learner-{uuid4().hex}@example.com",
        hashed_password="x",
        is_active=True,
        is_superuser=False,
        is_verified=True,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user.id


NOW = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


async def test_reseeding_vocabulary_keeps_progress_rows_joined_with_unchanged_ids(db_session):
    """The TA-2 question: after a reseed, every `user_word_progress` row
    still points at an existing word with an unchanged ID."""
    rows = _vocab_rows(50)
    await _load_vocab(db_session, rows)
    user_id = await _make_user(db_session)

    card = new_card(NOW)
    await queries.save_review(db_session, user_id, rows[0]["id"], card, Rating.GOOD, NOW)
    await queries.save_review(db_session, user_id, rows[1]["id"], card, Rating.GOOD, NOW)

    # Re-run the loader exactly as a reseed would — same deterministic IDs.
    await _load_vocab(db_session, rows)

    assert await db_session.scalar(select(func.count()).select_from(Vocabulary)) == 50
    joined = (await db_session.execute(
        select(UserWordProgress.word_id)
        .join(Vocabulary, Vocabulary.id == UserWordProgress.word_id)
        .where(UserWordProgress.user_id == user_id)
    )).scalars().all()
    assert set(joined) == {rows[0]["id"], rows[1]["id"]}


async def test_save_review_rejects_unknown_user(db_session):
    rows = _vocab_rows(1)
    await _load_vocab(db_session, rows)
    card = new_card(NOW)
    with pytest.raises(IntegrityError):
        async with db_session.begin_nested():
            await queries.save_review(
                db_session, uuid4(), rows[0]["id"], card, Rating.GOOD, NOW
            )


async def test_save_review_rejects_unknown_word(db_session):
    user_id = await _make_user(db_session)
    card = new_card(NOW)
    with pytest.raises(IntegrityError):
        async with db_session.begin_nested():
            await queries.save_review(
                db_session, user_id, uuid4(), card, Rating.GOOD, NOW
            )


async def test_unique_constraint_on_user_and_word(db_session):
    rows = _vocab_rows(1)
    await _load_vocab(db_session, rows)
    user_id = await _make_user(db_session)

    db_session.add(UserWordProgress(
        id=uuid4(), user_id=user_id, word_id=rows[0]["id"],
        state=1, step=0, stability=None, difficulty=None, due=NOW,
    ))
    await db_session.commit()

    with pytest.raises(IntegrityError):
        async with db_session.begin_nested():
            db_session.add(UserWordProgress(
                id=uuid4(), user_id=user_id, word_id=rows[0]["id"],
                state=1, step=0, stability=None, difficulty=None, due=NOW,
            ))
            await db_session.flush()


async def test_get_due_words_order_limit_and_language(db_session):
    es_rows = _vocab_rows(5, language_code="es")
    ja_rows = _vocab_rows(2, language_code="ja")
    await _load_vocab(db_session, es_rows + ja_rows)
    user_id = await _make_user(db_session)

    # Due at +3, +1, +2 minutes (earliest first expected: index 1, 2, 0).
    offsets = [3, 1, 2]
    for row, minutes in zip(es_rows[:3], offsets):
        card = new_card(NOW + timedelta(minutes=minutes))
        await queries.save_review(db_session, user_id, row["id"], card, Rating.GOOD, NOW)
    # A fourth word, due far in the future — must not come back as "due".
    future_card = new_card(NOW + timedelta(days=30))
    await queries.save_review(db_session, user_id, es_rows[3]["id"], future_card, Rating.GOOD, NOW)
    # A word in another language, due now — must be filtered out by language_code.
    ja_card = new_card(NOW)
    await queries.save_review(db_session, user_id, ja_rows[0]["id"], ja_card, Rating.GOOD, NOW)

    due = await queries.get_due_words(
        db_session, user_id, "es", now=NOW + timedelta(minutes=10), limit=10
    )
    assert [w.word_id for w in due] == [es_rows[1]["id"], es_rows[2]["id"], es_rows[0]["id"]]

    limited = await queries.get_due_words(
        db_session, user_id, "es", now=NOW + timedelta(minutes=10), limit=2
    )
    assert [w.word_id for w in limited] == [es_rows[1]["id"], es_rows[2]["id"]]

    none_yet = await queries.get_due_words(db_session, user_id, "es", now=NOW, limit=10)
    assert none_yet == []


async def test_get_fresh_words_excludes_seen_and_honours_placement_rank(db_session):
    rows = _vocab_rows(10)
    await _load_vocab(db_session, rows)
    user_id = await _make_user(db_session)

    # Placement starts the learner at frequency_rank 3 — ranks 1 and 2
    # are considered already known and must never appear as "fresh".
    await queries.set_language_state(db_session, user_id, "es", placement_rank=3)

    # Mark rank 4 (rows[3]) as already seen (has a progress row).
    card = new_card(NOW)
    await queries.save_review(db_session, user_id, rows[3]["id"], card, Rating.GOOD, NOW)

    # rank 1, 2 are below placement (not fresh); rank 4 is seen (not fresh);
    # ranks 3, 5, 6, 7, 8, 9, 10 remain, lowest rank first.
    expected = [rows[2]["id"], *[r["id"] for r in rows[4:10]]]
    fresh = await queries.get_fresh_words(db_session, user_id, "es", limit=10)
    assert [w.word_id for w in fresh] == expected
    assert all(w.frequency_rank >= 3 for w in fresh)

    capped = await queries.get_fresh_words(db_session, user_id, "es", limit=2)
    assert [w.word_id for w in capped] == expected[:2]


async def test_save_review_upserts_progress_and_appends_log(db_session):
    rows = _vocab_rows(1)
    await _load_vocab(db_session, rows)
    user_id = await _make_user(db_session)
    word_id = rows[0]["id"]

    first_card, _ = review(new_card(NOW), Rating.GOOD, NOW, enable_fuzzing=False)
    await queries.save_review(db_session, user_id, word_id, first_card, Rating.GOOD, NOW)

    later = NOW + timedelta(minutes=10)
    second_card, _ = review(first_card, Rating.AGAIN, later, enable_fuzzing=False)
    await queries.save_review(db_session, user_id, word_id, second_card, Rating.AGAIN, later)

    progress_rows = (await db_session.scalars(
        select(UserWordProgress).where(UserWordProgress.user_id == user_id)
    )).all()
    assert len(progress_rows) == 1
    assert progress_rows[0].state == second_card.state
    assert progress_rows[0].due == second_card.due
    assert progress_rows[0].updated_at >= progress_rows[0].created_at

    logs = (await db_session.scalars(
        select(ReviewLogEntry)
        .where(ReviewLogEntry.user_id == user_id)
        .order_by(ReviewLogEntry.id)
    )).all()
    assert [log.rating for log in logs] == [int(Rating.GOOD), int(Rating.AGAIN)]
    assert [log.reviewed_at for log in logs] == [NOW, later]


async def test_language_state_default_then_set(db_session):
    user_id = await _make_user(db_session)

    default = await queries.get_language_state(db_session, user_id, "es")
    assert default.placement_rank == 1
    assert default.focus_track is None

    # Re-reading must not create a second row.
    again = await queries.get_language_state(db_session, user_id, "es")
    assert again == default

    updated = await queries.set_language_state(
        db_session, user_id, "es", placement_rank=120, focus_track="fluency_news"
    )
    assert updated.placement_rank == 120
    assert updated.focus_track == "fluency_news"

    # Omitted keyword leaves the existing value alone.
    partial = await queries.set_language_state(db_session, user_id, "es", placement_rank=200)
    assert partial.placement_rank == 200
    assert partial.focus_track == "fluency_news"

    assert await db_session.scalar(
        select(func.count()).select_from(UserLanguageState)
        .where(UserLanguageState.user_id == user_id)
    ) == 1
