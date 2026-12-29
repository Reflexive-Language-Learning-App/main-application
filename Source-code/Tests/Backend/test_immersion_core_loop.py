"""TA-3: can a new learner go from an unknown word to a scheduled review?"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select, update

from app.main import app
from app.modules.content import make_word_id
from app.modules.content.models import Vocabulary
from app.modules.identity.models import User
from app.modules.identity.profiles import current_user
from app.modules.immersion import rating as rules
from app.modules.immersion.progress.models import ReviewLogEntry, UserWordProgress
from app.modules.immersion.scheduling.review import Rating

ORIGIN = {"Origin": "http://localhost:5173"}


@pytest.mark.parametrize("kwargs,expected", [
    (dict(correct=False, fast=False, response_ms=500), Rating.AGAIN),
    (dict(correct=True, fast=True, response_ms=900, previous_fast=[True]), Rating.GOOD),
    (dict(correct=True, fast=True, response_ms=900, previous_fast=[True, True]), Rating.EASY),
    (dict(correct=True, fast=True, response_ms=900, previous_fast=[False, True]), Rating.GOOD),
    (dict(correct=True, fast=False, response_ms=4000, recent_ms=[2000] * 15), Rating.HARD),
    (dict(correct=True, fast=False, response_ms=4000, recent_ms=[2000] * 14), Rating.GOOD),
    (dict(correct=True, fast=False, response_ms=3000, recent_ms=[2000] * 15), Rating.GOOD),
    # Over 1.5x a quick median but within FAST_MS is not Hard.
    (dict(correct=True, fast=False, response_ms=1400, recent_ms=[600] * 15), Rating.GOOD),
])
def test_rate(kwargs, expected):
    assert rules.rate(**{"previous_fast": [], "recent_ms": [], **kwargs}) == expected


@pytest.mark.parametrize("change,expected", [
    ({}, True), ({"response_ms": 1501}, False), ({"response_ms": None}, False),
    ({"backspaced": True}, False), ({"studied": True}, False), ({"correct": False}, False),
])
def test_is_fast(change, expected):
    base = dict(correct=True, response_ms=1500, backspaced=False, studied=False)
    assert rules.is_fast(**{**base, **change}) is expected


@pytest.fixture
async def learner(db_session):
    user = User(email=f"{uuid4()}@example.com", hashed_password="x",
                is_active=True, is_verified=True)
    db_session.add(user)
    words = []
    for rank, (word, gloss) in enumerate(
            [("casa", "house"), ("año", "year"), ("perro", "dog"), ("gato", "cat")], 1):
        row = Vocabulary(
            id=make_word_id("es", word, None, "t"), language_code="es", target_word=word,
            sense_tag="t", pos="noun", primary_english_gloss=gloss, accepted_answers=[word],
            grapheme_count=len(word), effort_units=len(word), frequency_rank=rank,
            source={"test": True})
        db_session.add(row)
        words.append((row.id, word))
    await db_session.commit()
    user_id = user.id
    app.dependency_overrides[current_user] = lambda: User(
        id=user_id, email="t@example.com", is_verified=True)
    yield user_id, words
    app.dependency_overrides.pop(current_user, None)


async def post(client, word, **extra):
    word_id, text = word
    body = {"answer_id": str(uuid4()), "word_id": str(word_id), "typed": text,
            "response_ms": 900, **extra}
    return await client.post("/api/immersion/answers", json=body, headers=ORIGIN)


async def test_unknown_word_to_scheduled_review(async_client, db_session, learner):
    user_id, words = learner
    items = (await async_client.get("/api/immersion/session")).json()["items"]
    assert [i["kind"] for i in items] == ["new"] * 4
    assert items[0]["answer"] == "casa" and items[0]["example_sentence"] is None

    first = (await post(async_client, words[0], studied=True)).json()
    assert (first["correct"], first["rating"]) == (True, Rating.GOOD)
    items = (await async_client.get("/api/immersion/session")).json()["items"]
    assert str(words[0][0]) not in [i["word_id"] for i in items]  # not due yet

    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    await db_session.execute(update(UserWordProgress).values(due=past))
    await db_session.commit()
    items = (await async_client.get("/api/immersion/session")).json()["items"]
    assert items[0]["kind"] == "review" and items[0]["answer"] is None
    again = (await post(async_client, words[0])).json()
    assert datetime.fromisoformat(again["due"]) > datetime.now(timezone.utc) + timedelta(days=1)


async def test_third_fast_answer_in_a_row_is_easy(async_client, learner):
    _, words = learner
    ratings = [(await post(async_client, w)).json()["rating"] for w in words[:3]]
    assert ratings == [Rating.GOOD, Rating.GOOD, Rating.EASY]
    assert (await post(async_client, words[3], skipped=True)).json()["rating"] == Rating.AGAIN


async def test_retry_and_early_answer_do_not_reschedule(async_client, db_session, learner):
    _, words = learner
    answer_id = str(uuid4())
    one = (await post(async_client, words[0], answer_id=answer_id)).json()
    two = (await post(async_client, words[0], answer_id=answer_id)).json()
    assert one == two
    assert (await post(async_client, words[0])).status_code == 409
    assert (await post(async_client, words[1], answer_id=answer_id)).status_code == 409
    logs = (await db_session.scalars(select(ReviewLogEntry))).all()
    assert [(log.response_ms, log.fast) for log in logs] == [(900, True)]


async def test_unknown_word_and_bad_timing(async_client, learner):
    _, words = learner
    assert (await post(async_client, (uuid4(), "x"))).status_code == 404
    assert (await post(async_client, words[0], response_ms=-1)).status_code == 422


async def test_endpoints_require_sign_in(async_client):
    for path in ("/api/identity/profile", "/api/immersion/session"):
        assert (await async_client.get(path)).status_code == 401


async def test_profile(async_client, learner):
    user_id, _ = learner
    body = (await async_client.get("/api/identity/profile")).json()
    assert body == {"id": str(user_id), "email": "t@example.com", "is_verified": True}


async def test_basic_catalogue_and_separate_modes(async_client, learner, db_session):
    _, words = learner
    catalogue = (await async_client.get("/api/immersion/learn")).json()
    assert catalogue["languages"] == ["es"] and not catalogue["ready"]
    await post(async_client, words[0], studied=True)
    await db_session.execute(update(UserWordProgress).values(due=datetime.now(timezone.utc)))
    await db_session.commit()
    for mode, kind, count in [("learn", "new", 3), ("review", "review", 1)]:
        response = await async_client.get(f"/api/immersion/session?mode={mode}&language=es")
        assert [i["kind"] for i in response.json()["items"]] == [kind] * count


async def test_lesson_resume_miss_graduation_and_conflicts(async_client, learner, db_session):
    user, words = learner
    uid, answer = words[0]
    await db_session.execute(update(Vocabulary).where(Vocabulary.id == uid).values(source={"ta35": "active"}))
    await db_session.execute(update(Vocabulary).where(Vocabulary.id == words[1][0]).values(source={"ta35": "withheld"}))
    await db_session.commit()
    for word, reason in zip(words, ["lesson_required", "suspended"]):
        r = await post(async_client, word)
        assert r.status_code == 409 and r.json()["detail"] == reason

    async def move(**body):
        return await async_client.post("/api/immersion/learn/common", json=body, headers=ORIGIN)

    assert (await move(token=str(uuid4()))).status_code == 409
    start = (await move()).json()
    assert start["phase"] == "study"
    assert (await move(restart=True)).status_code == 409
    choice = (await move(token=start["token"])).json()
    assert choice["phase"] == "recognise"
    assert (await move()).json() == choice
    assert (await move(token=start["token"])).json() == choice
    retry = (await move(token=choice["token"], typed="incorrect")).json()
    assert retry["phase"] == "recognise" and retry["feedback"].startswith("Try")
    progress = select(UserWordProgress).filter_by(user_id=user, word_id=uid)
    for phase in ["recall", "recap", "done"]:
        assert await db_session.scalar(progress) is None
        last = retry["token"]
        retry = (await move(token=last, typed=answer)).json()
        assert retry["phase"] == phase
    assert (await move(token=last, typed=answer)).json()["phase"] == "done"
    assert (await move(token=last, typed="different")).status_code == 409
    assert await db_session.scalar(progress) is not None
    assert len(list(await db_session.scalars(select(ReviewLogEntry)))) == 1


async def test_lost_review_ack_after_later_schedule_and_conflicting_retry(async_client, learner, db_session):
    _, words = learner
    key = str(uuid4())
    first = await post(async_client, words[0], answer_id=key, response_ms=610135)
    assert first.status_code == 200
    log = await db_session.scalar(select(ReviewLogEntry))
    assert log.response_ms is None and not log.fast
    await db_session.execute(update(UserWordProgress).values(due=datetime.now(timezone.utc)))
    await db_session.commit()
    assert (await post(async_client, words[0])).status_code == 200
    replay = await post(async_client, words[0], answer_id=key, response_ms=610135)
    assert replay.json() == first.json()
    conflict = await post(async_client, words[0], answer_id=key, response_ms=610135, skipped=True)
    assert conflict.status_code == 409
    assert len(list(await db_session.scalars(select(ReviewLogEntry)))) == 2


async def test_paused_lesson_pins_answers_and_refuses_suspended_word(async_client, learner, db_session):
    _, words = learner
    uid, answer = words[0]

    async def change(**fields):
        await db_session.execute(update(Vocabulary).filter_by(id=uid).values(**fields))
        await db_session.commit()

    await change(source={"ta35": "active"})
    path = "/api/immersion/learn/common"
    start = (await async_client.post(path, json={})).json()
    choice = (await async_client.post(path, json={"token": start["token"]})).json()
    await change(accepted_answers=["edited"])
    resume = (await async_client.post(path, json={})).json()
    assert resume == choice
    recall = await async_client.post(path, json={"token": choice["token"], "typed": answer})
    assert recall.json()["phase"] == "recall"
    await change(source={"ta35": "withheld"})
    for body in [{}, {"token": choice["token"]}, {"token": recall.json()["token"], "typed": answer}]:
        assert (await async_client.post(path, json=body)).status_code == 409
    assert await db_session.scalar(select(ReviewLogEntry)) is None
