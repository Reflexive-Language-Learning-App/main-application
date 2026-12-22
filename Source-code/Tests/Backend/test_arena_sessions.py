"""Exercise the HTTP boundary with frozen fixture members and a controlled DB clock."""
import asyncio
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
from random import Random
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.modules.identity.models import User
from app.modules.identity.profiles import current_active_user
from app.modules.reflex_arena import routes
from app.modules.reflex_arena.batches import Item, Pool, build_batch
from app.modules.reflex_arena.models import SprintRun
from app.modules.reflex_arena.scoring import Event, grade
from app.modules.reflex_arena.store import seed

ROOT = "/api/reflex-arena/sprints"
START = dict(language_code="es", mode="unranked_timed", duration_s=30)
EMPTY = dict(input_method="physical_mapped", words=[])


def vocabulary():
    return [dict(id=uuid4(), language_code="es", target_word=f"abc{i}",
                 sense_tag="t", pos="noun", primary_english_gloss=str(i),
                 accepted_answers=[f"abc{i}", "café"], context_hint=None,
                 effort_units=len(f"abc{i}"), grapheme_count=len(f"abc{i}"),
                 frequency_rank=i + 1) for i in range(301)]


def test_spelling_exclusion():
    pool = Pool.prepare(Item(uuid4(), 5, "mejor" if i < 2 else str(i)) for i in range(301))
    seen, spellings = set(), set()
    for _ in range(10):
        batch = build_batch(pool, Random(1), seen)
        for word in batch:
            assert word.spelling not in spellings
            seen.add(word.word_id)
            spellings.add(word.spelling)
    with pytest.raises(ValueError):
        build_batch(pool, Random(1), seen)


CASES = json.loads((Path(__file__).parents[1] / "Frontend/arena-oracle/score-cases.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])
def test_oracle(case):
    events, members = [], {}
    for w in case["words"]:
        if w["outcome"] == "unfinished":
            continue
        uid = uuid4()
        members[uid] = SimpleNamespace(effort_units=w["canonicalEffortUnits"],
                                       accepted_answers=[w["typedAnswer"]])
        events.append(Event(word_id=uid, reaction_ms=0, deleted_units=w["deletedUnits"],
                            typed_answer=w["typedAnswer"], is_skipped=w["outcome"] == "skipped"))
    scores = grade(events, members, True, 60)
    for field, key in zip(("net_score", "solved_units", "deleted_units", "accuracy", "skips", "words_solved"),
                          ("netScore", "solvedUnits", "deletedUnits", "accuracy", "skips", "wordsSolved")):
        assert scores[field] == pytest.approx(case["expected"][key])


@pytest.fixture
async def pilot(db_session, monkeypatch):
    user = User(email=f"{uuid4()}@example.com", hashed_password="x", is_active=True, is_verified=False)
    db_session.add(user)
    await seed(db_session, vocabulary(), {"test": True})
    await db_session.commit()
    clock = SimpleNamespace(t=0, user=user)

    async def stamp(db):
        return datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=clock.t)

    monkeypatch.setattr(routes, "now", stamp)
    app.dependency_overrides[current_active_user] = lambda: clock.user
    try:
        yield clock
    finally:
        app.dependency_overrides.pop(current_active_user, None)


async def launch(client):
    result = await client.post(ROOT + "/start", json=START)
    assert result.status_code == 200, result.text
    batch = result.json()
    return ROOT + "/" + batch["session_id"], batch["words"]


async def test_lifecycle(async_client, pilot):
    post = async_client.post
    ranked = dict(START, mode="ranked", duration_s=60)
    assert (await post(ROOT + "/start", json=ranked)).status_code == 403
    pilot.user.is_verified = True
    assert (await post(ROOT + "/start", json=ranked)).status_code == 200
    old, _ = await launch(async_client)
    path, words = await launch(async_client)
    assert (await post(old + "/begin")).status_code == 409
    batch = path + "/next-batch"
    assert (await post(batch, json={"batch_index": 1})).status_code == 409
    pilot.t = 600
    begin = (await post(path + "/begin")).json()
    pilot.t += 1
    assert (await post(path + "/begin")).json()["begin_at"] == begin["begin_at"]
    assert (await post(batch, json={"batch_index": 2})).status_code == 409
    seen = {w["word_id"] for w in words}
    for i in range(1, 10):
        refill = (await post(batch, json={"batch_index": i})).json()
        assert (await post(batch, json={"batch_index": i})).json() == refill
        seen.update(w["word_id"] for w in refill["words"])
    assert len(seen) == 300
    assert (await post(batch, json={"batch_index": 10})).status_code == 409
    path, _ = await launch(async_client)
    pilot.t += 601
    assert (await post(path + "/begin")).status_code == 410


@pytest.mark.parametrize("seconds,status", [(27.999, 409), (28, 200), (90, 200), (90.001, 410)])
async def test_window(async_client, pilot, seconds, status):
    path, _ = await launch(async_client)
    await async_client.post(path + "/begin")
    pilot.t = seconds
    assert (await async_client.post(path + "/submit", json=EMPTY)).status_code == status


async def test_forgery_and_replay(async_client, pilot, db_session):
    path, words = await launch(async_client)
    post = async_client.post
    await post(path + "/begin")
    pilot.t = 30
    url = path + "/submit"
    def event(i, **kw):
        return dict(dict(word_id=words[i]["word_id"], typed_answer="CAFE\u0301", reaction_ms=0,
                         deleted_units=1, is_skipped=False), **kw)
    for bad in [[event(1)], [event(0), event(0)], [event(0, word_id=str(uuid4()))],
                [event(0, deleted_units=-1)], [event(0, reaction_ms=30501)],
                [event(0, is_skipped=1)], [event(0, net_score=999)]]:
        assert (await post(url, json=dict(EMPTY, words=bad))).status_code == 422
    assert not await db_session.scalar(select(func.count()).select_from(SprintRun))
    log = [event(0, reaction_ms=30500), event(1, typed_answer="cafe"), event(2, is_skipped=True)]
    saved = (await post(url, json=dict(EMPTY, words=log))).json()
    assert saved == dict(net_score=4, solved_units=5, deleted_units=1, accuracy=5/6,
                         words_solved=1, skips=1, mismatches=1, units_per_sec=5/30)
    pilot.t = 900
    assert (await post(url, json=EMPTY)).json() == saved
    pilot.user = User(id=uuid4())
    assert (await post(url, json=EMPTY)).status_code == 404


async def test_parallel_requests(db_session):
    # Independent transactions in a disposable schema, never the application's tables.
    from app.core.db import Base
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool
    schema = "arena_" + uuid4().hex
    engine = create_async_engine(db_session.bind.engine.url, poolclass=NullPool,
                                 connect_args={"server_settings": {"search_path": schema}})
    try:
        async with engine.begin() as conn:
            await conn.execute(text(f"CREATE SCHEMA {schema}"))
            await conn.run_sync(Base.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as db:
            user = User(email="race@example.com", hashed_password="x", is_active=True)
            db.add(user)
            await seed(db, vocabulary(), {"test": True})
            await db.commit()

        async def start():
            async with AsyncSession(engine, expire_on_commit=False) as db:
                return await routes.start(routes.Start(**START), user, db)
        starts = await asyncio.gather(start(), start())
        from app.modules.reflex_arena.models import SprintSession
        async with AsyncSession(engine) as db:
            row = (await db.scalars(select(SprintSession).where(SprintSession.status == "issued"))).one()
            sid = row.session_id
            assert sid in {r["session_id"] for r in starts}
            row.begin_at = datetime.now(timezone.utc)
            row.status = "begun"
            await db.commit()

        async def request(refill):
            async with AsyncSession(engine, expire_on_commit=False) as db:
                row = await routes.owned(sid, user, db)
                if refill:
                    return await routes.refill(routes.Refill(batch_index=1), row, db)
                return await routes.submit(EMPTY, row, db)
        a, b = await asyncio.gather(request(True), request(True))
        assert a == b
        async with AsyncSession(engine) as db:
            row = await db.get(SprintSession, sid)
            row.begin_at -= timedelta(seconds=30)
            await db.commit()
        a, b = await asyncio.gather(request(False), request(False))
        assert a == b
        async with AsyncSession(engine) as db:
            assert await db.scalar(select(func.count()).select_from(SprintRun)) == 1
    finally:
        async with engine.begin() as conn:
            await conn.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
        await engine.dispose()


async def test_start_requires_auth(async_client):
    response = await async_client.post(ROOT + "/start", json=START)
    assert response.status_code == 401


async def test_ranked_frozen_and_start_only_verification(async_client, pilot, db_session):
    from app.modules.content.models import Vocabulary
    from uuid import UUID
    pilot.user.is_verified = True
    post = async_client.post
    assert (await post(ROOT + "/start", json=dict(START, mode="ranked"))).status_code == 422
    batch = (await post(ROOT + "/start", json=dict(START, mode="ranked", duration_s=60))).json()
    url = ROOT + "/" + batch["session_id"]
    pilot.user.is_verified = False
    assert (await post(url + "/submit", json=EMPTY)).status_code == 409
    assert (await post(url + "/begin")).status_code == 200
    words = batch["words"]
    mutable = await db_session.get(Vocabulary, UUID(words[0]["word_id"]))
    mutable.accepted_answers = ["changed"]
    await db_session.commit()
    pilot.t = 60
    events = [dict(word_id=w["word_id"], typed_answer="café", reaction_ms=100,
                   deleted_units=0, is_skipped=bool(i)) for i, w in enumerate(words[:2])]
    result = (await post(url + "/submit", json=dict(EMPTY, words=events))).json()
    assert result["solved_units"] == 5
    assert result["net_score"] == 5 - max(2, (words[1]["effort_units"] + 1) // 2)
    assert result["units_per_sec"] == 5 / 60
