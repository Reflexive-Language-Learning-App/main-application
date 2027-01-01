"""Experimental Spanish examples and preference isolation."""

from app.modules import content
from app.modules.immersion.sentences import Request, practice
from test_ta4_generated import install


async def test_opt_in_and_resume(db_session):
    cards = {}
    for word, pos in [("pan", "noun"), ("gustar", "verb")]:
        tag = pos + ".1"
        cards[content.make_word_id("es", word, None, tag)] = dict(
            word=word, pos=pos, sense_tag=tag, cue=word
        )
    user = await install(db_session, cards)

    async def call(action, **kwargs):
        return await practice(Request(action=action, topic="food", **kwargs), user, db_session)

    assert not (await call("save", preferences={}))["preferences"].experimental
    await call("save", preferences={"experimental": True})
    assert (await call("open"))["eligible"] == 0
    await call("save", preferences={"unrestricted": True})
    attempt = (await call("start", mode="cloze"))["attempt"]
    assert attempt["prompt"] == "Me ___ el pan."
    assert attempt["credits"][0]["id"] == 4482654
    for enabled in (False, True):
        await call("save", preferences={"experimental": enabled, "unrestricted": True})
    assert (await call("open"))["attempt"]["token"] == attempt["token"]
    graded = await call("grade", token=attempt["token"], answer="gusta")
    assert graded["attempt"]["result"] == {"correct": True, "solution": "Me gusta el pan."}
