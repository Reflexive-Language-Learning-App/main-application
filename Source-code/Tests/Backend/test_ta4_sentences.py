"""Track A sentence practice against the existing isolated PostgreSQL fixture."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.modules.content import FOOD, make_word_id
from app.modules.content.models import Vocabulary
from app.modules.identity.models import User
from app.modules.immersion.progress.models import ReviewLogEntry, UserWordProgress
from app.modules.immersion.sentences import Request, pick, practice


def test_inventory_has_unique_prompts_and_exhausts_before_repeat():
    pool = list(FOOD.values())
    assert len({s.translation for s in pool}) == len(pool) == 312
    assert len({s.sentence for s in pool}) == len(pool)
    recent = []
    for _ in pool:
        recent.append(pick(pool, recent))
    assert len(set(recent)) == len(pool)
    assert pick([pool[0]], recent) == pool[0]


@pytest.fixture
async def pilot(db_session):
    user = User(email=f"{uuid4()}@example.com", hashed_password="unused")
    db_session.add(user)
    for rank, (word, pos, gloss) in enumerate([
        ("agua", "noun", "water"), ("hoy", "adv", "today"),
        ("querer", "verb", "to want"), ("beber", "verb", "to drink"),
    ], 1):
        tag = pos + ".1"
        db_session.add(Vocabulary(
            id=make_word_id("es", word, None, tag), language_code="es",
            target_word=word, pos=pos, sense_tag=tag, primary_english_gloss=gloss,
            accepted_answers=[word], grapheme_count=len(word), effort_units=len(word),
            frequency_rank=rank, source={"ta35": "active"},
        ))
    await db_session.commit()

    async def call(action, **kwargs):
        return await practice(Request(action=action, **kwargs), user.id, db_session)

    return user.id, call


def schedule(user_id, minutes):
    return UserWordProgress(
        id=uuid4(), user_id=user_id, word_id=make_word_id("es", "agua", None, "noun.1"),
        state=1, due=datetime.now(timezone.utc) + timedelta(minutes=minutes),
    )


@pytest.mark.parametrize("mode,answer", [
    ("cloze", " QUIERO "), ("jumbler", "Hoy quiero beber agua"),
])
async def test_resume_grade_and_due_transition(pilot, db_session, mode, answer):
    user, call = pilot
    assert (await call("open"))["eligible"] == 0
    card = schedule(user, 30)
    db_session.add(card)
    await db_session.commit()
    item = (await call("start", mode=mode))["attempt"]
    assert item["popup"] and {n["term"] for n in item["notes"]} == {"hoy", "beber"}
    token = item["token"]
    await call("continue", token=token)
    resumed = (await call("open"))["attempt"]
    assert resumed == {**item, "popup": False}
    card.due = datetime.now(timezone.utc) - timedelta(seconds=1)
    await db_session.commit()
    result = await call("grade", token=token, answer=answer)
    assert result["eligible"] == 0 and result["due"] == 1
    assert result["attempt"]["result"] == {"correct": True, "solution": "Hoy quiero beber agua."}
    assert await call("grade", token=token, answer="wrong") == result
    assert (await call("next", token=token))["attempt"] is None
    with pytest.raises(HTTPException) as error:
        await call("grade", token=token, answer=answer)
    assert error.value.status_code == 409
    assert await db_session.scalar(select(ReviewLogEntry.id)) is None


async def test_guest_import_never_overwrites_account_or_creates_credit(pilot, db_session):
    _, call = pilot
    await call("import", preferences={"unrestricted": True})
    await call("import", preferences={"unrestricted": False})
    item = (await call("start", mode="cloze"))["attempt"]
    assert item["notes"] and not item["popup"]
    wrong = await call("grade", token=item["token"], answer="quieres")
    assert not wrong["attempt"]["result"]["correct"]
    await call("save", preferences={"quiet": True})
    assert (await call("open"))["attempt"] is None
    assert await db_session.scalar(select(UserWordProgress.id)) is None
    assert await db_session.scalar(select(ReviewLogEntry.id)) is None


async def test_quiet_keeps_notes_and_unrestricted_cannot_restore_withdrawn_sense(pilot, db_session):
    user, call = pilot
    db_session.add(schedule(user, 30))
    await db_session.commit()
    item = (await call("start", mode="cloze"))["attempt"]
    await call("continue", token=item["token"], preferences={"quiet": True})
    await call("exit", token=item["token"])
    other = (await call("start", mode="jumbler"))["attempt"]
    assert not other["popup"] and other["notes"] == item["notes"]
    verb = await db_session.get(Vocabulary, make_word_id("es", "querer", None, "verb.1"))
    verb.source = {"ta35": "withheld"}
    await db_session.commit()
    await call("save", preferences={"unrestricted": True})
    result = await call("open")
    assert result["available"] == 0 and result["attempt"] is None
