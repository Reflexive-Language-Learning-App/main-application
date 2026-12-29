"""Local Spanish Arena V2 release. Default to a read-only preflight."""
import argparse
import asyncio
from hashlib import sha256
import json
from pathlib import Path
from uuid import UUID
from zipfile import ZipFile

from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.modules import content
from app.modules.reflex_arena.batches import effort_units
from app.modules.reflex_arena.models import ArenaPool
from app.modules.reflex_arena.store import seed, snapshot
from app.modules.reflex_arena.v2 import IDENTITY, REPORT, SOURCE, is_release
from . import ta35
from .reconcile_spanish import read


def inputs(c, c3, acceptance):
    with ZipFile(acceptance) as archive:
        report = archive.read("summary.json")
    if sha256(report).hexdigest() != REPORT:
        raise ValueError("Expected the accepted C.3 report")
    result = json.loads(report)
    if result["identity_digest"] != IDENTITY or result["passed"] is not True:
        raise ValueError("Acceptance mismatch")
    history, cards = ta35.read_review(c)
    refills = ta35.read_refills(c3, history, cards)
    words = []
    for entry in read(c3, IDENTITY)["rows"]:
        word = entry["word"]
        words.append(dict(
            id=UUID(entry["proposed_id"]), language_code="es", target_word=word,
            reading=None, sense_tag=entry["sense_tag"], pos=entry["pos"],
            primary_english_gloss=entry["cue"], context_hint=entry["hint"] or None,
            accepted_answers=entry["answers"], grapheme_count=len(word),
            effort_units=effort_units(word), frequency_rank=entry["rank"],
        ))
    if not is_release(snapshot(words, SOURCE)[2]):
        raise ValueError("Unexpected C.3 snapshot")
    return history, cards, refills, words


async def install(db, history, cards, refills, words, *, apply=False):
    if apply:
        await db.execute(text(
            "LOCK TABLE vocabulary, arena_pool, arena_pool_member IN SHARE ROW EXCLUSIVE MODE"
        ))
    rows = await ta35.spanish_rows(db)
    if not ta35.project_extension(rows, history, cards, refills)[0]:
        raise ValueError("Apply the 84 learning refills first")
    pools = {p.pool_version: p for p in await db.scalars(
        select(ArenaPool).where(ArenaPool.language_code == "es")
    )}
    if 1 not in pools or (2 in pools and not is_release(pools[2].manifest)):
        raise ValueError("Missing V1 or conflicting V2")
    extras = ta35.arena_only_ids()
    if {w["id"] for w in words} - (cards.keys() | refills.keys()) != extras:
        raise ValueError("Unrecognized new senses")
    if bool(extras & rows.keys()) != (2 in pools):
        raise ValueError("Incomplete prior import")
    for word in words:
        uid = word["id"]
        if uid not in rows:
            if uid not in extras:
                raise ValueError("Missing shared word")
            continue
        row = rows[uid]
        if any(getattr(row, k) != word[k] for k in (
            "language_code", "target_word", "reading", "sense_tag", "pos"
        )):
            raise ValueError("Content identity changed")
        if uid in extras and any(getattr(row, k) != v for k, v in word.items()):
            raise ValueError("Arena-only word drift")
    if 2 in pools:
        # The existing-version branch checks every frozen member without inserting.
        await seed(db, words, SOURCE, version=2)
        return "already installed"
    if not apply:
        return "ready"
    await content.ensure_words(db, [w for w in words if w["id"] in extras],
                               {"ta35": "arena_only", "review": IDENTITY})
    await seed(db, words, SOURCE, version=2)
    if set(await content.available(db, "es")) != cards.keys() | refills.keys():
        raise ValueError("Learning membership changed")
    if await content.reviewable(db, extras):
        raise ValueError("Arena-only sense eligible for review")
    return "installed"


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("c", "c3", "acceptance"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    release = inputs(args.c, args.c3, args.acceptance)
    cfg = get_settings()
    url = make_url(str(cfg.database_url))
    if (url.host not in ("localhost", "127.0.0.1", "::1") or url.query
            or not url.database or url.database == make_url(str(cfg.test_database_url)).database):
        raise ValueError("Use a dedicated local development database")
    engine = create_async_engine(url)
    try:
        async with AsyncSession(engine) as db, db.begin():
            if not args.apply:
                await db.execute(text("SET TRANSACTION READ ONLY"))
            state = await install(db, *release, apply=args.apply)
        print(url.database, "Spanish Arena V2:", state)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
