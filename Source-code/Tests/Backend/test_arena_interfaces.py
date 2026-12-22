"""Cross-module contracts introduced by the Arena architecture cleanup."""
from dataclasses import FrozenInstanceError
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules import content, identity
from app.modules.content.models import Vocabulary
from app.modules.identity.models import User
from app.modules.reflex_arena.routes import START_NAMESPACE, lock_start


def word():
    return dict(id=uuid4(), language_code="es", target_word="casa",
                sense_tag=uuid4().hex, pos="noun", primary_english_gloss="house",
                context_hint="building", accepted_answers=["casa"], effort_units=4,
                grapheme_count=4, frequency_rank=1)


async def test_content_ensure_keeps_existing_data_and_respects_rollback(db_session):
    db = db_session
    first = word()
    await content.ensure_words(db, [first], {"version": 1})
    await content.ensure_words(db, [dict(first, context_hint="new", frequency_rank=9)],
                               {"version": 2})
    saved = await db.get(Vocabulary, first["id"])
    assert (saved.context_hint, saved.frequency_rank, saved.source) == ("building", 1, {"version": 1})
    extra = word()
    with pytest.raises(ValueError, match="changed sense"):
        async with db.begin_nested():
            await content.ensure_words(db, [extra, dict(first, primary_english_gloss="home")], {})
    assert await db.get(Vocabulary, extra["id"]) is None
    assert (await content.get_words(db, [first["id"]]))[first["id"]].primary_english_gloss == "house"


@pytest.mark.parametrize("verified", [False, True])
async def test_public_account_is_a_frozen_projection(verified):
    user = User(id=uuid4(), is_verified=verified, email="private@example.com")
    account = await identity.active_account(user)
    assert vars(account) == {"id": user.id, "is_verified": verified}
    with pytest.raises(FrozenInstanceError):
        account.is_verified = not verified


@pytest.mark.parametrize("finish", ["commit", "rollback"])
async def test_start_lock_is_transactional_and_separate_from_immersion(db_session, finish):
    engine = db_session.bind.engine
    uid = uuid4()
    async with AsyncSession(engine) as first, AsyncSession(engine) as other:
        async def available(key):
            return await other.scalar(select(func.pg_try_advisory_xact_lock(
                START_NAMESPACE, func.hashtext(str(key)))))

        await lock_start(first, uid)
        assert not await available(uid)
        assert await available(uuid4())
        # Track A uses the one-argument advisory lock space for the same UUID.
        assert await other.scalar(select(func.pg_try_advisory_xact_lock(func.hashtext(str(uid)))))
        await getattr(first, finish)()
        assert await available(uid)
