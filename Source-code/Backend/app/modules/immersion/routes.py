"""Immersion module. TA-3: the core loop (learn batches and review sessions).

Sentences, audio and images are placeholders (`null`) for now.
"""

from hashlib import sha256
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.answer_rules import is_correct
from app.core.db import get_async_session
from app.modules import content
from app.modules.identity import current_user_id
from app.modules.immersion import rating as rules
from app.modules.immersion.progress import queries
from app.modules.immersion.scheduling.queue import assemble_queue
from app.modules.immersion.scheduling.review import new_card, review

from .lessons import inventory, router as lesson_router
from .sentences import router as sentence_router

router = APIRouter()

SESSION_SIZE = 20
FRESH_CAP = 8


class SessionItem(BaseModel):
    word_id: UUID
    kind: Literal["review", "new"]
    language_code: str
    prompt: str
    pos: str
    hint: str | None
    # Sent only for new words, for the study card.
    answer: str | None = None
    reading: str | None = None
    example_sentence: str | None = None
    audio_url: str | None = None
    image_url: str | None = None


class StudySession(BaseModel):
    items: list[SessionItem]


class AnswerIn(BaseModel):
    answer_id: UUID  # made by the client, so a retry is not scheduled twice
    word_id: UUID
    typed: str = Field(default="", max_length=100)
    response_ms: int | None = Field(default=None, ge=0)
    backspaced: bool = False
    skipped: bool = False
    studied: bool = False  # the learner saw the answer just before typing


class AnswerOut(BaseModel):
    correct: bool
    rating: int
    answer: str
    due: datetime


@router.get("/session", response_model=StudySession)
async def get_session(
    language: str | None = None,
    mode: Literal["learn", "review", "mixed"] = "mixed",
    user_id: UUID = Depends(current_user_id),
    db: AsyncSession = Depends(get_async_session),
    topic: str | None = None,
) -> StudySession:
    languages = await content.list_languages(db)
    if language is None:
        language = languages[0] if languages else None
    elif language not in languages:
        raise HTTPException(404, detail={"error": "unsupported_language"})
    if language is None:
        return StudySession(items=[])
    now = datetime.now(timezone.utc)
    members = None
    if topic is not None:
        topics, _, _ = await inventory(db, user_id, language)
        if mode != "review" or topic not in topics:
            raise HTTPException(422, "Expected a valid review topic.")
        members = set(topics[topic][2])
    due = [] if mode == "learn" else await queries.get_due_words(
        db, user_id, language, now, SESSION_SIZE, members=members
    )
    fresh = [] if mode == "review" or await content.released(db, language) else await queries.get_fresh_words(db, user_id, language, FRESH_CAP)
    plan = assemble_queue(due, [], fresh, size=SESSION_SIZE, fresh_cap=FRESH_CAP)
    words = await content.learning_words(db, plan.ordered)
    new_ids = set(plan.fresh)
    items = []
    for word_id in plan.ordered:
        word, is_new = words[word_id], word_id in new_ids
        items.append(SessionItem(
            word_id=word_id,
            language_code=word.language_code,
            kind="new" if is_new else "review",
            prompt=word.primary_english_gloss,
            pos=word.pos,
            hint=word.context_hint,
            answer=word.target_word if is_new else None,
            reading=word.reading if is_new else None,
        ))
    return StudySession(items=items)


@router.post("/answers", response_model=AnswerOut)
async def submit_answer(
    body: AnswerIn,
    user_id: UUID = Depends(current_user_id),
    db: AsyncSession = Depends(get_async_session),
) -> AnswerOut:
    word = (await content.learning_words(db, [body.word_id])).get(body.word_id)
    if word is None:
        raise HTTPException(404, detail={"error": "unknown_word"})
    answer, accepted, language = word.target_word, word.accepted_answers, word.language_code

    await queries.lock_user(db, user_id)
    card = await queries.get_card(db, user_id, body.word_id)

    fingerprint = sha256(body.model_dump_json().encode()).hexdigest()
    previous = await queries.get_review_by_answer(db, body.answer_id)
    if previous is not None:
        if previous.user_id != user_id or previous.word_id != body.word_id or card is None:
            raise HTTPException(409, detail={"error": "answer_id_reused"})
        if previous.receipt:
            if previous.receipt["request"] != fingerprint:
                raise HTTPException(409, detail={"error": "answer_id_reused"})
            return AnswerOut.model_validate(previous.receipt["result"])
        # Pre-migration reviews have no recorded request or original due date.
        return AnswerOut(correct=previous.rating > 1, rating=previous.rating,
                         answer=answer, due=card.due)

    now = datetime.now(timezone.utc)
    if not await content.reviewable(db, [body.word_id]):
        raise HTTPException(409, detail="suspended")
    if card is None and await content.released(db, language):
        raise HTTPException(409, detail="lesson_required")
    if card is not None and card.due > now:
        raise HTTPException(409, detail={"error": "not_due"})

    # Old installed clients can report background time above ten minutes.
    if body.response_ms is not None and body.response_ms > 600_000:
        body.response_ms = None
    correct = not body.skipped and is_correct(body.typed, accepted)
    # "Studied" only means anything on a word's first review.
    studied = body.studied and card is None
    fast = rules.is_fast(correct=correct, response_ms=body.response_ms,
                         backspaced=body.backspaced, studied=studied)
    flags, times = await queries.get_answer_history(
        db, user_id, language, window=rules.MEDIAN_WINDOW)
    rating = rules.rate(correct=correct, fast=fast, response_ms=body.response_ms,
                        previous_fast=flags, recent_ms=times)
    next_card, _ = review(card or new_card(now), rating, now)
    result = AnswerOut(correct=correct, rating=int(rating), answer=answer, due=next_card.due)
    await queries.save_review(
        db, user_id, body.word_id, next_card, rating, now,
        receipt={"request": fingerprint, "result": result.model_dump(mode="json")},
        answer_id=body.answer_id, response_ms=body.response_ms, fast=fast)
    return result


router.include_router(lesson_router)
router.include_router(sentence_router)
