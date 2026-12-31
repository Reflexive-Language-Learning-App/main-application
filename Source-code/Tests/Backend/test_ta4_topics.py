"""Topic discovery, isolation and upgrading from the original TA-4 patch."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.modules import content
from app.modules.content.models import Vocabulary
from app.modules.identity.models import User
from app.modules.immersion.lessons import catalogue
from app.modules.immersion.progress.models import UserLanguageState, UserWordProgress
from app.modules.immersion.routes import get_session
from app.modules.immersion.sentences import Request, practice


@pytest.fixture
async def learner(db_session):
    user = User(email=f"{uuid4()}@example.org", hashed_password="unused")
    db_session.add(user)
    for rank, (word, pos) in enumerate([
        ("agua", "noun"), ("hoy", "adv"), ("querer", "verb"), ("beber", "verb")
    ], 1):
        tag = pos + ".1"
        db_session.add(Vocabulary(
            id=content.make_word_id("es", word, None, tag), language_code="es",
            target_word=word, sense_tag=tag, pos=pos, primary_english_gloss=word,
            accepted_answers=[word], grapheme_count=len(word), effort_units=len(word),
            frequency_rank=rank, source={"ta35": "active"},
        ))
    await db_session.commit()
    return user.id


async def test_catalogue_publishes_only_installed_sentences(learner, db_session):
    result = await catalogue("es", learner, db_session)
    counts = {topic["key"]: topic["sentence_count"] for topic in result["topics"]}
    assert counts["food"] == 1
    food = next(t for t in result["topics"] if t["key"] == "food")
    assert food["sentence_eligible"] == 0 and food["sentence_examples"] == ["agua"]
    await practice(Request(action="save", preferences={"unrestricted": True}), learner, db_session)
    expanded = await catalogue("es", learner, db_session)
    food = next(t for t in expanded["topics"] if t["key"] == "food")
    assert food["sentence_eligible"] == 1 and food["sentence_examples"] == []
    assert counts["cook"] == counts["common"] == counts["family"] == 0
    with pytest.raises(HTTPException) as exc:
        await practice(Request(action="open", topic="cook"), learner, db_session)
    assert exc.value.status_code == 404


async def test_topic_review_excludes_unrelated_due_cards(learner, db_session):
    for word, tag in [("agua", "noun.1"), ("beber", "verb.1")]:
        db_session.add(UserWordProgress(
            id=uuid4(), user_id=learner, word_id=content.make_word_id("es", word, None, tag),
            state=1, due=datetime.now(timezone.utc) - timedelta(hours=1),
        ))
    await db_session.commit()
    session = await get_session("es", "review", learner, db_session, topic="cook")
    assert [item.prompt for item in session.items] == ["beber"]
    general = await get_session("es", "review", learner, db_session)
    assert len(general.items) == 2


async def test_existing_attempt_survives_upgrade_and_topic_switch(learner, db_session, monkeypatch):
    async def call(topic, action="open", **kw):
        return await practice(Request(topic=topic, action=action, **kw), learner, db_session)

    await call("food", "save", preferences={"unrestricted": True})
    started = await call("food", "start", mode="cloze")
    row = await db_session.get(UserLanguageState, (learner, "es"))
    row.sentence_practice = {
        **row.sentence_practice["topics"]["food"],
        "preferences": {"unrestricted": True},
    }
    await db_session.commit()
    monkeypatch.setitem(content.SENTENCE_BANKS["es"], "cook", {})
    assert (await call("cook"))["attempt"] is None
    assert (await call("food"))["attempt"] == started["attempt"]
