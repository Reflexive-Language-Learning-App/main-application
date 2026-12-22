"""Spanish text sprints. One transaction per request, no process-local state."""
from datetime import timedelta
from random import SystemRandom
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.modules.identity import ActiveAccount, active_account
from .batches import build_batch
from .limits import BEGIN_LIMIT, MAX_BATCHES, EARLY_S, LATE_S, SLACK_MS
from .models import ArenaMember, ArenaPool, SprintRun, SprintSession
from .scoring import Submission, grade
from .store import load_pool

router = APIRouter(prefix="/sprints")
Active = Annotated[ActiveAccount, Depends(active_account)]
DB = Annotated[AsyncSession, Depends(get_async_session)]
METRICS = ("net_score", "solved_units", "deleted_units", "accuracy",
           "skips", "words_solved", "mismatches", "units_per_sec")


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid")
    language_code: Literal["es"]
    mode: Literal["unranked_timed", "ranked"]
    duration_s: Literal[30, 60]


class Refill(BaseModel):
    model_config = ConfigDict(extra="forbid")
    batch_index: StrictInt = Field(ge=1)


async def now(db):
    # Transaction time may predate waiting for the row lock.
    return await db.scalar(select(func.clock_timestamp()))


async def owned(session_id: UUID, user: Active, db: DB):
    row = await db.scalar(select(SprintSession).where(
        SprintSession.session_id == session_id,
        SprintSession.user_id == user.id).with_for_update())
    if row is None:
        raise HTTPException(404, "SESSION_NOT_FOUND")
    if row.status == "replaced":
        raise HTTPException(409, "SESSION_REPLACED")
    return row


Owned = Annotated[SprintSession, Depends(owned)]


def issued(row):
    return [UUID(value) for batch in row.batches for value in batch]


async def frozen(db, row, ids):
    rows = await db.scalars(select(ArenaMember).where(
        ArenaMember.pool_id == row.pool_id, ArenaMember.word_id.in_(ids)))
    return {m.word_id: m for m in rows}


async def issue(db, row, index):
    if index == len(row.batches):
        try:
            pool = await load_pool(db, row.pool_id)
            batch = build_batch(pool, SystemRandom(), set(issued(row)))
        except ValueError as exc:
            raise HTTPException(409, "POOL_EXHAUSTED") from exc
        row.batches = [*row.batches, [str(item.word_id) for item in batch]]
    ids = [UUID(value) for value in row.batches[index]]
    members = await frozen(db, row, ids)
    return dict(session_id=row.session_id, batch_index=index, words=[
        dict(word_id=m.word_id, prompt=m.primary_english_gloss, pos=m.pos,
             context_hint=m.context_hint, accepted_answers=m.accepted_answers,
             answer=m.target_word, effort_units=m.effort_units)
        for m in (members[word_id] for word_id in ids)])


# Two-int PostgreSQL advisory keys are separate from Immersion's bigint
# keys. "AREN" identifies this operation. A hash collision only queues starts.
START_NAMESPACE = 0x4152454E


async def lock_start(db: AsyncSession, user_id: UUID) -> None:
    """Serialize creation even when this account has no previous session."""
    await db.execute(select(func.pg_advisory_xact_lock(
        START_NAMESPACE, func.hashtext(str(user_id))
    )))


@router.post("/start")
async def start(body: Start, user: Active, db: DB):
    if body.mode == "ranked":
        if not user.is_verified:
            raise HTTPException(403, "EMAIL_NOT_VERIFIED")
        if body.duration_s != 60:
            raise HTTPException(422, "INVALID_DURATION")
    await lock_start(db, user.id)
    pool = await db.scalar(select(ArenaPool).where(
        ArenaPool.language_code == body.language_code,
        ArenaPool.pool_version == 1))
    if pool is None:
        raise HTTPException(503, "POOL_UNAVAILABLE")
    previous = await db.scalar(select(SprintSession).where(
        SprintSession.user_id == user.id,
        SprintSession.status.in_(("issued", "begun"))).with_for_update())
    stamp = await now(db)
    if previous:
        deadline = (previous.begin_at + timedelta(seconds=previous.duration_s + LATE_S)
                    if previous.begin_at else previous.started_at + BEGIN_LIMIT)
        previous.status = "expired" if stamp > deadline else "replaced"
        await db.flush()
    row = SprintSession(**body.model_dump(), session_id=uuid4(), user_id=user.id,
                        started_at=stamp, status="issued", batches=[],
                        pool_id=pool.id, pool_version=pool.pool_version)
    result = await issue(db, row, 0)
    db.add(row)
    await db.commit()
    return result


@router.post("/{session_id}/begin")
async def begin(row: Owned, db: DB):
    stamp = await now(db)
    if row.status == "expired":
        raise HTTPException(410, "SESSION_EXPIRED")
    if row.begin_at is None:
        if stamp > row.started_at + BEGIN_LIMIT:
            raise HTTPException(410, "SESSION_EXPIRED")
        row.begin_at, row.status = stamp, "begun"
        await db.commit()
    return dict(begin_at=row.begin_at, server_now=stamp)


def elapsed(row, stamp):
    if row.status == "expired":
        raise HTTPException(410, "SESSION_EXPIRED")
    if row.begin_at is None:
        raise HTTPException(409, "NOT_BEGUN")
    return (stamp - row.begin_at).total_seconds()


@router.post("/{session_id}/next-batch")
async def refill(body: Refill, row: Owned, db: DB):
    if row.status == "submitted":
        raise HTTPException(409, "ALREADY_SUBMITTED")
    if elapsed(row, await now(db)) >= row.duration_s:
        raise HTTPException(410, "PLAY_ENDED")
    if body.batch_index >= MAX_BATCHES:
        raise HTTPException(409, "BATCH_LIMIT")
    if body.batch_index > len(row.batches):
        raise HTTPException(409, "BATCH_OUT_OF_ORDER")
    result = await issue(db, row, body.batch_index)
    await db.commit()
    return result


@router.post("/{session_id}/submit")
async def submit(body: dict, row: Owned, db: DB):
    # Lock and verify ownership before replay. Saved results outlive the window.
    if row.status == "submitted":
        run = await db.get(SprintRun, row.session_id)
        return {key: getattr(run, key) for key in METRICS}
    stamp = await now(db)
    seconds = elapsed(row, stamp)
    if seconds < row.duration_s - EARLY_S:
        raise HTTPException(409, "SUBMIT_EARLY")
    if seconds > row.duration_s + LATE_S:
        raise HTTPException(410, "SUBMIT_LATE")
    try:
        data = Submission.model_validate(body)
    except ValidationError as exc:
        raise HTTPException(422, "INVALID_LOG") from exc
    ids = [event.word_id for event in data.words]
    order = issued(row)
    if not set(ids).issubset(order):
        raise HTTPException(422, "UNISSUED_WORD")
    if ids != order[:len(ids)]:
        raise HTTPException(422, "INVALID_ORDER")
    if sum(event.reaction_ms for event in data.words) > row.duration_s * 1000 + SLACK_MS:
        raise HTTPException(422, "TIME_BUDGET")
    scores = grade(data.words, await frozen(db, row, ids), row.mode == "ranked", row.duration_s)
    db.add(SprintRun(session_id=row.session_id, user_id=row.user_id,
                     language_code=row.language_code, pool_version=row.pool_version,
                     mode=row.mode, duration_s=row.duration_s, input_method=data.input_method,
                     created_at=stamp, **scores))
    row.status = "submitted"
    await db.commit()
    return {key: scores[key] for key in METRICS}
