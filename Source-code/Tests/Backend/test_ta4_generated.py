"""Exercise generation follows installed lesson cards and topic memberships."""

from uuid import uuid4

from app.modules import content
from app.modules.content.models import Vocabulary
from app.modules.identity.models import User
from app.modules.immersion.lessons import catalogue
from app.modules.immersion.sentences import Request, practice


async def install(db, cards):
    user = User(email=f"{uuid4()}@example.org", hashed_password="unused")
    db.add(user)
    for rank, (uid, card) in enumerate(cards.items(), 1):
        text = card["word"]
        db.add(
            Vocabulary(
                id=uid,
                language_code="es",
                target_word=text,
                pos=card["pos"],
                sense_tag=card["sense_tag"],
                primary_english_gloss="old definition",
                accepted_answers=[text],
                grapheme_count=len(text),
                effort_units=len(text),
                frequency_rank=rank,
                source={"ta35": "active", "lesson_card": {"cue": card["cue"]}},
            )
        )
    await db.commit()
    return user.id


async def test_dynamic_language_cards(db_session):
    cards = {}
    for text, pos, cue in [
        ("madre", "noun", "mother"),
        ("hablar", "verb", "to speak"),
        ("hoy", "adv", "today"),
        ("querer", "verb", "to want"),
        ("escribir", "verb", "to write"),
    ]:
        tag = pos + ".1"
        cards[content.make_word_id("es", text, None, tag)] = dict(
            word=text, pos=pos, sense_tag=tag, cue=cue
        )
    user = await install(db_session, cards)

    async def call(action, **kwargs):
        return await practice(
            Request(action=action, topic="family", **kwargs), user, db_session
        )

    topics = {t["key"]: t for t in (await catalogue("es", user, db_session))["topics"]}
    assert topics["family"]["sentence_count"] == topics["common"]["sentence_count"] == 1
    assert topics["family"]["sentence_eligible"] == 0
    await call("save", preferences={"unrestricted": True})
    attempt = (await call("start", mode="cloze"))["attempt"]
    assert attempt["translation"] == "I want to talk about the mother today."
    assert attempt["prompt"] == "Hoy ___ hablar sobre la madre."
    assert {note["term"] for note in attempt["notes"]} == {"hoy", "hablar"}
    row = await db_session.get(
        Vocabulary, content.make_word_id("es", "hablar", None, "verb.1")
    )
    row.source = {"ta35": "arena_only"}
    await db_session.commit()
    topics = {t["key"]: t for t in (await catalogue("es", user, db_session))["topics"]}
    assert topics["family"]["sentence_count"] == 0
    assert topics["common"]["sentence_count"] == 1
