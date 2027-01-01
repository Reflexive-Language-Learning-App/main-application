"""TA-3.5. Serialize cursor movement and first scheduling in one transaction."""

from copy import deepcopy
from hashlib import sha256
from datetime import datetime, timezone
from random import sample, shuffle
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.answer_rules import is_correct
from app.core.db import get_async_session
from app.modules import content
from app.modules.identity import current_user_id
from .progress import queries
from .progress.models import LessonProgress, UserLanguageState, UserWordProgress
from .scheduling.review import Rating, new_card, review

router = APIRouter()
PHASES = ("study", "recognise", "recall", "recap")


class Move(BaseModel):
    token: UUID | None = None
    typed: str = Field(default="", max_length=100)
    restart: bool = False


async def inventory(db, user, lang):
    state = await db.get(UserLanguageState, (user, lang))
    available = await content.available(db, lang)
    eligible = set(available)
    common = (
        available
        if not state or state.placement_rank <= 1
        else await content.available(db, lang, state.placement_rank)
    )
    seen = set(
        await db.scalars(
            select(UserWordProgress.word_id).where(UserWordProgress.user_id == user)
        )
    )
    topics = {
        k: (title, path, common if k == "common" else [i for i in ids if i in eligible])
        for k, (title, path, ids) in content.topics(lang, include_refills=True).items()
    }
    return topics, seen, available


@router.get("/learn")
async def catalogue(
    language: str | None = None,
    user: UUID = Depends(current_user_id),
    db: AsyncSession = Depends(get_async_session),
):
    languages = await content.list_languages(db)
    if language not in languages:
        language = "es" if "es" in languages or not languages else languages[0]
    topics, seen, available = await inventory(db, user, language)
    active = await db.scalars(
        select(LessonProgress)
        .where(
            LessonProgress.user_id == user,
            LessonProgress.topic.startswith(language + "/"),
        )
        .order_by(LessonProgress.updated_at.desc())
    ) if available else []
    continuing = [row.topic.split("/", 1)[1] for row in active if row.state["queue"]]
    due = await queries.get_due_words(
        db, user, language, datetime.now(timezone.utc), len(seen)
    )
    local = await content.words_in_language(db, seen, language)
    valid = await content.reviewable(db, local)
    paused = len(local - valid)
    due_ids = {item.word_id for item in due}
    upcoming = await db.scalar(select(UserWordProgress.due).where(
        UserWordProgress.user_id == user,
        UserWordProgress.word_id.in_(valid - due_ids)
    ).order_by(UserWordProgress.due).limit(1)) if valid - due_ids else None
    # Only curated topics need a search index. Never include accepted answers.
    curated = {i for k, (_, _, ids) in topics.items() if k != "common" for i in ids}
    words = await content.learning_words(db, curated)
    active = set(available)
    account = await db.get(UserLanguageState, (user, language)) if language in content.SENTENCE_BANKS else None
    practice = (account.sentence_practice or {}) if account else {}
    unrestricted = practice.get("preferences", {}).get("unrestricted", False)
    if practice.get("preferences", {}).get("experimental", False):
        banks = await content.retrieval_banks(db, language, topics, active)
        extra = {item.vocabulary for item in banks.get("common", {}).values()} - words.keys()
        if extra:
            words.update(await content.learning_words(db, extra))
    else:
        banks = content.sentence_banks(language, topics, words, active)
    learned = seen - due_ids
    counts = {}
    suggestions = {}
    for key, bank in banks.items():
        installed = bank.values()
        unlocked = sum(unrestricted or item.vocabulary in learned for item in installed)
        counts[key] = (len(installed), unlocked)
        if installed and not unlocked:
            required = {item.vocabulary for item in installed}
            suggestions[key] = [
                words[uid].target_word for uid in topics[key][2]
                if uid in required and uid in words
            ][:3]
    return dict(
        language=language,
        languages=languages,
        ready=bool(available),
        due=len(due),
        paused=paused,
        introduced=len(set(available) & seen),
        next_due=upcoming,
        continuing=continuing,
        topics=[
            dict(
                key=k,
                sentence_count=counts.get(k, (0, 0))[0],
                sentence_eligible=counts.get(k, (0, 0))[1],
                sentence_examples=suggestions.get(k, []),
                title=t,
                path=p,
                total=len(ids),
                remaining=len(set(ids) - seen),
                starter=k in content.STARTERS,
                due=len(set(ids) & due_ids),
                terms=[(words[i].target_word, words[i].primary_english_gloss)
                       for i in ids if i in words] if k != "common" else [],
            )
            for k, (t, p, ids) in topics.items()
        ],
    )


def initial(ids, words):
    # Never accept a different meaning or spelling after a break.
    cards = {
        str(i): dict(
            prompt=words[i].primary_english_gloss,
            hint=words[i].context_hint,
            pos=words[i].pos,
            answer=words[i].target_word,
            accepted=list(words[i].accepted_answers),
        )
        for i in ids
    }
    return dict(
        cards=cards,
        queue=[[phase, str(i)] for phase in PHASES for i in ids],
        token=str(uuid4()),
        misses=[],
        feedback=None,
    )


def show(state):
    queue = state["queue"]
    out = dict(
        token=state["token"],
        feedback=state["feedback"],
        size=len(state["cards"]),
        remaining=sum(p == "recap" for p, _ in queue),
    )
    if not queue:
        return dict(out, phase="done")
    phase, uid = queue[0]
    card = state["cards"][uid]
    return dict(
        out,
        phase=phase,
        prompt=card["prompt"],
        hint=card["hint"],
        pos=card["pos"],
        answer=card["answer"] if phase == "study" else None,
        options=state.get("options", []) if phase == "recognise" else [],
    )


@router.post("/learn/{key}")
async def lesson(
    key: str,
    body: Move,
    language: str = "es",
    user: UUID = Depends(current_user_id),
    db: AsyncSession = Depends(get_async_session),
):
    await queries.lock_user(db, user)
    topic = language + "/" + key
    row = await db.get(LessonProgress, (user, topic))

    state = deepcopy(row.state) if row else {}
    if body.token:
        if not state:
            raise HTTPException(409, "reload")
        if str(body.token) != state["token"]:
            if state.get("last_token") == str(body.token) and state["last_request"] != sha256(
                body.model_dump_json().encode()
            ).hexdigest():
                raise HTTPException(409, "lesson_token_reused")
            # Do not advance twice. Recheck eligibility before displaying a paused card.
            if not state["queue"]:
                return show(state)
            body = Move()
    # A typical step touches only the current lesson, even in the frequency list.
    if state.get("queue") and not body.restart:
        ids = [UUID(i) for i in state["cards"]]
        eligible = await content.active_ids(db, ids)
        seen = set(
            await db.scalars(
                select(UserWordProgress.word_id).where(
                    UserWordProgress.user_id == user, UserWordProgress.word_id.in_(ids)
                )
            )
        )
    else:
        eligible = set()
    if not eligible or len(eligible) != len(state["cards"]):
        topics, seen, _ = await inventory(db, user, language)
        if state.get("queue") and key in topics and not topics[key][2]:
            raise HTTPException(409, "topic_suspended")
        if key not in topics or not topics[key][2]:
            raise HTTPException(404, "topic_unavailable")
        ids = topics[key][2]
        fresh = [i for i in ids if i not in seen]
    if body.restart and state and body.token is None:
        raise HTTPException(409, "reload_before_restart")
    if not state.get("queue") or body.restart:
        if not fresh:
            return dict(phase="done", remaining=0, size=0, feedback=None)
        chosen = (
            [UUID(i) for i in state.get("cards", {}) if UUID(i) in fresh]
            if body.restart
            else []
        )
        chosen = chosen or fresh[:5]
        state = initial(chosen, await content.learning_words(db, chosen))
        if body.restart and row:
            state["misses"] = [i for i in row.state["misses"] if i in state["cards"]]
        if not row:
            row = LessonProgress(user_id=user, topic=topic)
            db.add(row)
    else:
        queue = state["queue"]
        outstanding = {UUID(i) for _, i in queue}
        if not outstanding <= set(ids):
            if not fresh:
                await db.delete(row)
                await db.commit()
                return dict(
                    phase="done", remaining=0, size=0, feedback="Content changed."
                )
            state = initial(fresh[:5], await content.learning_words(db, fresh[:5]))
            state["feedback"] = "Content changed. This lesson has been refreshed."
        else:
            pending = [pair for pair in queue if UUID(pair[1]) not in seen]
            if pending != queue:
                state.update(
                    queue=pending,
                    token=str(uuid4()),
                    feedback="Progress synced from another lesson.",
                )
            elif body.token:
                phase, uid = pending.pop(0)
                card = state["cards"][uid]
                state.update(queue=pending, token=str(uuid4()), feedback=None)
                if phase != "study":
                    if not is_correct(body.typed, card["accepted"]):
                        # Retry at the end of this phase, before any later phase.
                        at = next(
                            (n for n, (p, _) in enumerate(pending) if p != phase),
                            len(pending),
                        )
                        pending.insert(at, [phase, uid])
                        state["feedback"] = "Try again · " + card["answer"]
                        if uid not in state["misses"]:
                            state["misses"].append(uid)
                    else:
                        state["feedback"] = "Correct"
                        if phase == "recap":
                            now = datetime.now(timezone.utc)
                            rating = (
                                Rating.HARD if uid in state["misses"] else Rating.GOOD
                            )
                            card_state, _ = review(new_card(now), rating, now)
                            await queries.save_review(
                                db,
                                user,
                                UUID(uid),
                                card_state,
                                rating,
                                now,
                                commit=False,
                            )
    if state["queue"] and state["queue"][0][0] == "recognise":
        uid = state["queue"][0][1]
        if state.get("option_token") != state["token"]:
            card = state["cards"][uid]
            pool = [UUID(i) for i in state["cards"]]
            if len(pool) < 4:
                pool += content.topics(language, include_refills=True)[key][2][:12]
                pool = list(await content.active_ids(db, pool))
                if len(pool) < 4:
                    pool += (await content.available(db, language))[:12]
            words = await content.learning_words(db, pool)
            others = list(
                dict.fromkeys(
                    w.target_word
                    for w in words.values()
                    if w.target_word not in card["accepted"]
                    and w.primary_english_gloss != card["prompt"]
                )
            )
            options = [card["answer"]] + sample(others, min(3, len(others)))
            shuffle(options)
            state.update(options=options, option_token=state["token"])
    if body.token:
        state["last_token"] = str(body.token)
        state["last_request"] = sha256(body.model_dump_json().encode()).hexdigest()
    row.state = state
    await db.commit()
    return show(state)
