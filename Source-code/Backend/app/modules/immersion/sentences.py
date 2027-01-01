"""Server-owned topic practice. Sentence attempts never write vocabulary grades."""

from copy import deepcopy
from datetime import datetime, timezone
from random import choice, choices, sample, shuffle
from typing import Literal
from unicodedata import normalize
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.modules import content
from app.modules.identity import current_user_id
from .progress.models import UserLanguageState, UserWordProgress
from .progress.queries import lock_user

router = APIRouter(prefix="/sentences")


class Preferences(BaseModel):
    quiet: bool = False
    unrestricted: bool = False
    experimental: bool = False


class Request(BaseModel):
    action: Literal[
        "open", "save", "import", "start", "continue", "grade", "next", "exit"
    ]
    topic: str | None = None
    preferences: Preferences | None = None
    mode: Literal["jumbler", "cloze"] | None = None
    token: UUID | None = None
    answer: str = Field(default="", max_length=160)


def pick(pool, recent):
    # Prefer unseen examples across both modes. Break ties by recent pattern and noun.
    last = recent[-1] if recent else None
    seen = {item.key: i for i, item in enumerate(recent)}

    def score(item):
        return (
            item == last,
            item.key in seen,
            seen.get(item.key, -1),
            bool(last and item.pattern == last.pattern),
            bool(last and item.vocabulary == last.vocabulary),
            bool(last and item.chunks[2] == last.chunks[2]),
        )

    best = min(map(score, pool))
    return choice([x for x in pool if score(x) == best])


def pick_retrieved(pool, recent):
    """Prefer unused rows, then diversify the frame, verb and focus."""
    positions = {item.key: i for i, item in enumerate(recent)}
    unused = [item for item in pool if item.key not in positions]
    if not unused:
        return min(pool, key=lambda item: positions[item.key])
    options = sample(unused, min(len(unused), 24))
    if not recent:
        return choice(options)
    previous = recent[-1]
    for fields in (("frame","target","vocabulary"), ("target","vocabulary"), ("target","frame")):
        diverse = [item for item in options if all(getattr(item,f)!=getattr(previous,f) for f in fields)]
        if diverse:
            options = diverse
            break
    def weight(item):
        penalty = sum(
            (2*(item.target==old.target)+2*(item.vocabulary==old.vocabulary)+1.5*(item.frame==old.frame))/lag**2
            for lag,old in enumerate(reversed(recent[-4:]),1)
        )
        return 2**(-penalty)
    return choices(options, weights=list(map(weight,options)))[0]


def begin(item, mode):
    chunks = list(item.chunks)
    shuffle(chunks)
    if tuple(chunks) == item.chunks:
        chunks.reverse()
    return dict(
        key=item.key, mode=mode, token=str(uuid4()), chunks=chunks, skipped=False
    )


def grade(item, mode, answer):
    solution = item.sentence if mode == "jumbler" else item.pattern
    correct = (
        normalize("NFC", " ".join(answer.split())).casefold() == solution.casefold()
    )
    return dict(correct=correct, solution=item.solution)


@router.get("/{language}/preferences", response_model=Preferences)
async def read_preferences(
    language: str,
    user: UUID = Depends(current_user_id),
    db: AsyncSession = Depends(get_async_session),
):
    """Opening Settings must not start, resume or migrate a sentence attempt."""
    if language not in content.SENTENCE_BANKS:
        raise HTTPException(404, "Unsupported study language.")
    row = await db.get(UserLanguageState, (user, language))
    state = (row.sentence_practice or {}) if row else {}
    return Preferences(**state.get("preferences", {}))


@router.post("/{language}")
async def practice(
    req: Request,
    user: UUID = Depends(current_user_id),
    db: AsyncSession = Depends(get_async_session),
    language: str = "es",
):
    banks = content.SENTENCE_BANKS.get(language, {})
    # A pre-upgrade client omitted the topic when there was only one bank.
    key = req.topic if req.topic is not None else next(iter(banks), None) if len(banks) == 1 else None
    if not banks or (key not in content.topics(language) and req.action not in ("save", "import")):
        raise HTTPException(404, "No sentence inventory for this topic.")
    await lock_user(db, user)
    row = await db.get(UserLanguageState, (user, language))
    if row is None:
        await db.execute(
            insert(UserLanguageState)
            .values(user_id=user, language_code=language)
            .on_conflict_do_nothing()
        )
        row = await db.get(UserLanguageState, (user, language))
    state = deepcopy(row.sentence_practice or {})
    prefs = Preferences(**state.get("preferences", {}))
    if req.action in ("save", "import"):
        if not req.preferences:
            raise HTTPException(422, "Missing preferences.")
        if req.action == "save" or "preferences" not in state:
            prefs = req.preferences.model_copy()
            if "experimental" not in req.preferences.model_fields_set:
                prefs.experimental = state.get("preferences", {}).get("experimental", False)
        state["preferences"] = prefs.model_dump()
        row.sentence_practice = state
        await db.commit()
        return dict(preferences=prefs)
    topics = content.topics(language, include_refills=True).copy()
    active = set(await content.available(db, language))
    common = active if row.placement_rank <= 1 else set(await content.available(db, language, row.placement_rank))
    topics["common"] = (*topics["common"][:2], common)
    ids = {i for k, (_, _, members) in topics.items() if k != "common" for i in members}
    if prefs.experimental:
        generated = await content.retrieval_banks(db, language, topics, active, only=key)
    else:
        words = await content.learning_words(db, ids & active)
        generated = content.sentence_banks(language, topics, words, active, only=key)
    if key not in generated:
        raise HTTPException(404, "No sentence inventory for this topic.")
    bank = generated[key]
    # Migrate the previous single-bank cursor by sentence identity.
    cursors = state.setdefault("topics", {})
    if "attempt" in state or "recent" in state:
        legacy = {field: state.pop(field) for field in ("attempt", "recent", "retries") if field in state}
        prior = (legacy.get("attempt") or {}).get("key")
        ids = [prior] if prior else legacy.get("recent", [])[-1:]
        for home, inventory in banks.items():
            if any(uid in inventory for uid in ids):
                cursors.setdefault(home, legacy)
                break
    if prefs.experimental:
        cursors = state.setdefault("retrieval_topics", {})
    cursor = cursors.setdefault(key, {})
    attempt = cursor.get("attempt")
    if req.action in ("continue", "grade", "next", "exit"):
        if not attempt or str(req.token) != attempt["token"]:
            raise HTTPException(409, "Reload the current exercise.")
    if req.action == "continue":
        attempt["skipped"] = True
        if req.preferences:
            prefs.quiet = req.preferences.quiet
            state["preferences"] = prefs.model_dump()

    support_keys = {topic for example in bank.values() for topic, _ in example.support}
    memberships = {topic: set(topics[topic][2]) for topic in support_keys | {key}}
    home_ids = memberships[key]
    relevant = active.intersection(set().union(*memberships.values()))
    now = datetime.now(timezone.utc)
    progress = dict(
        (
            await db.execute(
                select(UserWordProgress.word_id, UserWordProgress.due).where(
                    UserWordProgress.user_id == user,
                    UserWordProgress.word_id.in_(relevant),
                )
            )
        ).all()
    )
    learned = {word for word, due in progress.items() if due > now}
    available = list(bank.values())
    pool = [s for s in available if prefs.unrestricted or s.vocabulary in learned]
    item = bank.get(attempt["key"]) if attempt else None
    # A due date can pass while typing or preparing. Keep the issued exercise
    # until it ends, but never serve withdrawn content or bypass a new lock.
    if (
        req.action == "exit"
        or item not in available
        or (item not in pool and not attempt.get("unlocked"))
    ):
        attempt = None
    if req.action == "start" and attempt:
        raise HTTPException(409, "Resume the current exercise.")
    if req.action == "start" and not req.mode:
        raise HTTPException(422, "Choose a mode.")
    if req.action == "next" and attempt and "result" not in attempt:
        raise HTTPException(409, "Answer first.")
    if req.action == "next" and not pool:
        attempt = None
    if pool and (req.action == "start" or (req.action == "next" and attempt)):
        history = [k for k in cursor.get("recent", []) if k in bank]
        if prefs.experimental and all(s.key in history for s in pool):
            history = history[-1:] if len(pool) > 1 else []
        recent = [bank[k] for k in history]
        # Revisit a missed verb after two intervening examples, with new context.
        candidates = pool
        retries = cursor.setdefault("retries", {})
        for verb, delay in list(retries.items()):
            if delay:
                retries[verb] -= 1
            elif candidates is pool:
                alternatives = [
                    s for s in pool if s.pattern == verb and s not in recent
                ]
                if alternatives:
                    candidates = alternatives
                    del retries[verb]
        item = pick_retrieved(candidates, recent) if prefs.experimental else pick(candidates, recent)
        cursor["recent"] = (history + [item.key])[-len(bank) :]
        attempt = begin(item, req.mode if req.action == "start" else attempt["mode"])
        attempt["unlocked"] = item.vocabulary in learned
    view = None
    if attempt:
        if req.action == "grade" and "result" not in attempt:
            attempt["result"] = grade(item, attempt["mode"], req.answer)
            if not attempt["result"]["correct"]:
                cursor.setdefault("retries", {})[item.pattern] = 2
        missing = [(key, uid) for key, uid in item.support if uid not in learned]
        words = (
            await content.learning_words(db, [uid for _, uid in missing])
            if missing
            else {}
        )
        notes = []
        for key, uid in missing:
            members = memberships[key] & active
            notes.append(
                dict(
                    term=words[uid].target_word,
                    meaning=words[uid].primary_english_gloss,
                    due=uid in progress,
                    key=key,
                    topic=topics[key][0],
                    completed=len(members & progress.keys()),
                    total=len(members),
                )
            )
        view = dict(
            token=attempt["token"],
            mode=attempt["mode"],
            translation=item.translation,
            infinitive=item.infinitive,
            chunks=attempt["chunks"] if attempt["mode"] == "jumbler" else [],
            prompt=(
                item.prompt
                if attempt["mode"] == "cloze"
                else ""
            ),
            notes=notes,
            popup=bool(
                notes
                and not (
                    prefs.quiet
                    or prefs.unrestricted
                    or attempt["skipped"]
                    or "result" in attempt
                )
            ),
            result=attempt.get("result"),
        )
        if prefs.experimental:
            view["credits"] = [dict(id=i, author=name) for i,name in item.credits]
    cursor["attempt"] = attempt
    row.sentence_practice = state
    await db.commit()
    return dict(
        preferences=prefs, available=len(available), eligible=len(pool), attempt=view,
        due=len((home_ids & progress.keys()) - learned),
    )
