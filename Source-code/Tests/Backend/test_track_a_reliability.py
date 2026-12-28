"""Isolated schemas allow real commits and independent connections without touching fixtures."""
import asyncio
from uuid import uuid4

import pytest
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.core.db import Base
from app.modules.content.models import Vocabulary
from app.modules.identity.models import User
from app.modules.immersion.progress.models import ReviewLogEntry, UserWordProgress
from app.modules.immersion.routes import AnswerIn, submit_answer
from extra_content import ta35


@pytest.fixture
async def isolated():
    url = get_settings().test_database_url
    schema = "ta_" + uuid4().hex
    admin = create_async_engine(url)
    engine = create_async_engine(url, connect_args={"server_settings": {"search_path": schema}})
    async with admin.begin() as conn:
        await conn.execute(text(f"CREATE SCHEMA {schema}"))
    try:
        yield engine
    finally:
        await engine.dispose()
        async with admin.begin() as conn:
            await conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
        await admin.dispose()


async def seed(engine):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    uid, wid = uuid4(), uuid4()
    async with AsyncSession(engine) as db:
        db.add(User(id=uid, email="test@example.org", hashed_password="unused", is_verified=True))
        db.add(Vocabulary(id=wid, language_code="es", target_word="casa", sense_tag="test",
                          pos="noun", primary_english_gloss="house", accepted_answers=["casa"],
                          frequency_rank=1, source={}, grapheme_count=4, effort_units=4))
        await db.commit()
    return uid, wid


async def test_two_tabs_one_commit(isolated):
    user, word = await seed(isolated)
    body = AnswerIn(answer_id=uuid4(), word_id=word, typed="casa")
    barrier = asyncio.Barrier(2)

    async def tab():
        async with AsyncSession(isolated) as db:
            await db.connection()
            await barrier.wait()
            return await submit_answer(body.model_copy(), user, db)

    a, b = await asyncio.wait_for(asyncio.gather(tab(), tab()), 15)
    assert a == b
    async with AsyncSession(isolated) as db:
        for table in [UserWordProgress, ReviewLogEntry]:
            assert len(list(await db.scalars(select(table)))) == 1


async def test_failed_import_rolls_back_metadata_and_additions(isolated, monkeypatch):
    monkeypatch.setattr(ta35, "create_async_engine", lambda _: isolated)
    url = get_settings().test_database_url
    with pytest.raises(ValueError, match="missing vocabulary"):
        await ta35.update(url, {}, {}, True)
    _, word = await seed(isolated)
    with pytest.raises(ValueError, match="Missing original"):
        await ta35.update(url, {uuid4(): {}}, {}, True)
    # Invalid addition after projection forces a real NOT NULL failure at commit.
    added = uuid4()
    monkeypatch.setattr(ta35, "project", lambda *_: (
        False, {added: {"id": added}}, {word: {"ta35": "active"}, added: {"ta35": "active"}}))
    with pytest.raises(IntegrityError):
        await ta35.update(url, {}, {}, True)
    async with AsyncSession(isolated) as db:
        assert (await db.get(Vocabulary, word)).source == {}
        assert await db.get(Vocabulary, added) is None


async def test_migrate_and_guard_rollback(isolated):
    _, word = await seed(isolated)
    scripts = ScriptDirectory.from_config(Config("alembic.ini"))

    def exercise(conn):
        with Operations.context(MigrationContext.configure(conn)):
            lessons = scripts.get_revision("a35e20261228").module
            receipts = scripts.get_revision("a35f20261228").module
            receipts.downgrade()
            lessons.downgrade()
            lessons.upgrade()
            receipts.upgrade()
            conn.execute(text("SELECT receipt FROM review_logs LIMIT 0"))
            conn.execute(text("UPDATE vocabulary SET source=jsonb_build_object('ta35','active') WHERE id=:id"),
                         {"id": word})
            with pytest.raises(RuntimeError, match="backup"):
                lessons.downgrade()
            conn.execute(text("SELECT state FROM lesson_progress LIMIT 0"))

    async with isolated.begin() as conn:
        await conn.run_sync(exercise)


async def test_import_rejects_unknown_revision_or_incomplete_head(isolated, monkeypatch):
    await seed(isolated)
    monkeypatch.setattr(ta35, "create_async_engine", lambda _: isolated)
    monkeypatch.setattr(ta35, "project", lambda *_: (True, {}, {}))
    url = get_settings().test_database_url
    async with isolated.begin() as conn:
        await conn.execute(text("CREATE TABLE alembic_version(version_num text)"))
        await conn.execute(text("INSERT INTO alembic_version VALUES ('old')"))
    with pytest.raises(ValueError, match="Expected TA-3"):
        await ta35.update(url, {}, {}, True)
    async with isolated.begin() as conn:
        await conn.execute(text("UPDATE alembic_version SET version_num='a35f20261228'"))
        await conn.execute(text("ALTER TABLE review_logs DROP COLUMN receipt"))
    with pytest.raises(ValueError, match="receipt"):
        await ta35.update(url, {}, {}, True)


async def test_simultaneous_first_session_open(isolated):
    from app.modules.immersion.progress.queries import get_language_state

    user, _ = await seed(isolated)
    async def open_tab():
        async with AsyncSession(isolated) as db:
            return await get_language_state(db, user, "es")

    a, b = await asyncio.gather(open_tab(), open_tab())
    assert a == b and a.placement_rank == 1


async def test_two_tabs_finish_same_recap_once(isolated):
    from app.modules.immersion.lessons import Move, lesson
    user, word = await seed(isolated)
    async with AsyncSession(isolated) as db:
        row = await db.get(Vocabulary, word)
        row.source = {"ta35": "active"}
        await db.commit()
        step = await lesson("common", Move(), user=user, db=db)
        for phase in ["recognise", "recall", "recap"]:
            step = await lesson("common", Move(token=step["token"], typed="casa"), user=user, db=db)
            assert step["phase"] == phase
    barrier = asyncio.Barrier(2)

    async def finish():
        async with AsyncSession(isolated) as db:
            await db.connection()
            await barrier.wait()
            return await lesson("common", Move(token=step["token"], typed="casa"), user=user, db=db)

    first, second = await asyncio.wait_for(asyncio.gather(finish(), finish()), 15)
    assert first == second and first["phase"] == "done"
    async with AsyncSession(isolated) as db:
        assert len(list(await db.scalars(select(ReviewLogEntry)))) == 1
        assert len(list(await db.scalars(select(UserWordProgress)))) == 1
