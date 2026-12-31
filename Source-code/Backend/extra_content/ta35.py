"""Stage 4.5C local Track A pilot only. Stop the app and see TA35.md first."""

import argparse
import asyncio
from collections import Counter
from hashlib import sha256
import json
import os
import subprocess
import sys
from uuid import UUID
from zipfile import ZipFile

from sqlalchemy import inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.modules.content import make_word_id, topics
from app.modules.content.models import Vocabulary
from app.modules.identity import models as identity_models  # noqa: F401 - register FK
from app.modules.immersion.progress.models import LessonProgress
from app.modules.reflex_arena.batches import effort_units
from app.core.config import get_settings

# Exact offline review manifest and original V1 vocabulary in frequency order.
DIGEST = "2969bf90e867cdf5e1766feaa2e4b20438fe7ee5aba80e8bf0d3dc26a0eabd58"
BASE = "e12ddf6768156fee6dca729ecbe0508d26b59a84eebcd2438469318e28651579"


def read_review(path):
    with ZipFile(path) as z:
        raw = z.read("identity.json")
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Expected original Stage-4.5C-Review.zip identity.json")
    manifest = json.loads(raw)
    history = {UUID(h["original_id"]): h for h in manifest["history"]}
    cards = {UUID(c["proposed_id"]): c for c in manifest["rows"]}
    if len(cards) != 2000 or len(history) != 2000:
        raise ValueError("Incomplete mapping")
    for uid, c in cards.items():
        if (
            uid != make_word_id("es", c["word"], None, c["sense_tag"])
            or c["word"] not in c["answers"]
        ):
            raise ValueError(f"Invalid identity {uid}")
        if c["original_id"]:
            h = history[UUID(c["original_id"])]
            if h["proposed_id"] != str(uid) or h["disposition"] != c["mapping"]:
                raise ValueError(f"Invalid history {uid}")
    for key, (_, _, ids) in topics("es").items():
        if set(ids) - cards.keys():
            raise ValueError(f"Review catalogue references for {key}")
    print("Track A pilot only:", Counter(c["mapping"] for c in cards.values()))
    return history, cards


def project(rows, history, cards):
    if not history.keys() <= rows.keys():
        raise ValueError("Missing original Spanish identities. Seed accepted V1 first.")
    original = sorted((rows[i] for i in history), key=lambda w: w.frequency_rank)
    fields = [c.name for c in Vocabulary.__table__.columns if c.name != "source"]
    data = [{k: getattr(w, k) for k in fields} for w in original]
    if (
        sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()
        != BASE
    ):
        raise ValueError(
            "Unexpected Spanish V1 data. No overwrite. Use the original V1 seed."
        )
    added = {}
    metadata = {}
    for uid, h in history.items():
        if uid not in cards:
            metadata[uid] = {
                "ta35": "withheld" if h["disposition"] == "withheld" else "retired",
                "decision": h["decision"],
                "review": DIGEST,
            }
    # Preserve existing placement positions. Append new families in catalogue order.
    next_rank = len(history)
    for uid, c in sorted(cards.items(), key=lambda pair: (pair[1]["rank"], pair[0])):
        word = c["word"]
        metadata[uid] = {
            "ta35": "active",
            "review": DIGEST,
            "lesson_card": {
                "cue": c["cue"],
                "hint": c["hint"] or None,
                "answers": c["answers"],
            },
        }
        if uid in history:
            continue
        if c["original_id"]:
            rank = rows[UUID(c["original_id"])].frequency_rank
        else:
            next_rank += 1
            rank = next_rank
        added[uid] = dict(
            id=uid,
            language_code="es",
            target_word=word,
            reading=None,
            sense_tag=c["sense_tag"],
            pos=c["pos"],
            primary_english_gloss=c["cue"],
            context_hint=c["hint"] or None,
            accepted_answers=c["answers"],
            grapheme_count=len(word),
            effort_units=effort_units(word),
            frequency_rank=rank,
        )
    done = rows.keys() == metadata.keys()
    if not done and rows.keys() != history.keys():
        raise ValueError("Unexpected Spanish membership. No partial import.")
    for uid, w in rows.items():
        if done:
            if any(w.source.get(k) != v for k, v in metadata[uid].items()) or any(
                getattr(w, k) != v for k, v in added.get(uid, {}).items()
            ):
                raise ValueError(f"Conflicting pilot content {uid}")
        elif w.source.keys() & metadata[uid].keys():
            raise ValueError(f"Conflicting metadata {uid}")
    return done, added, metadata


def read_refills(path, history, cards):
    """Use the same pinned selection as D. Never substitute C.3 for the C pilot."""
    from extra_content.reconcile_spanish import C3, plan, read

    timed = read(path, C3)
    original = {"rows": list(cards.values()), "history": list(history.values())}
    result = plan(original, timed, topics("es"))
    if len(result["general_additions"]) != 84 or len(result["separate_senses"]) != 6:
        raise ValueError("Unexpected refill membership")
    lookup = {row["proposed_id"]: row for row in timed["rows"]}
    refills = {UUID(uid): lookup[uid] for uid in result["general_additions"]}
    original_topics = topics("es")
    expanded = topics("es", include_refills=True)
    if original_topics.keys() != expanded.keys():
        raise ValueError("Unexpected topic keys")
    for key, (_, _, ids) in expanded.items():
        original_ids = original_topics[key][2]
        if (ids[:len(original_ids)] != original_ids
                or set(ids[len(original_ids):]) - refills.keys()):
            raise ValueError(f"Unexpected refill references for {key}")
    return refills


def arena_only_ids():
    return {make_word_id("es", word, None, tag) for word, tag in (
        ("importar", "verb.3"), ("cámara", "noun.2"), ("mal", "noun.2"),
        ("mayor", "adj.2"), ("reducir", "verb.2"), ("periodo", "noun.2"),
    )}


def learning_rows(rows):
    """Only allow a complete, marked set of the six C.3 Arena-only identities."""
    from extra_content.reconcile_spanish import C3

    extra = rows.keys() & arena_only_ids()
    if not extra:
        return rows
    if extra != arena_only_ids() or any(
        rows[i].source.get("ta35") != "arena_only" or rows[i].source.get("review") != C3
        or make_word_id("es", rows[i].target_word, rows[i].reading, rows[i].sense_tag) != i
        for i in extra
    ):
        raise ValueError("Inconsistent Arena-only identities")
    return {i: row for i, row in rows.items() if i not in extra}


async def spanish_rows(db):
    return {w.id: w for w in await db.scalars(
        select(Vocabulary).where(Vocabulary.language_code == "es")
    )}


def project_extension(rows, history, cards, refills):
    """Validate complete C before appending or verifying the optional extension."""
    from extra_content.reconcile_spanish import C3

    if refills.keys() & (history.keys() | cards.keys()):
        raise ValueError("Refill would overwrite a Spanish identity")
    rows = learning_rows(rows)
    current = {uid: w for uid, w in rows.items() if uid not in refills}
    ready, _, _ = project(current, history, cards)
    if not ready:
        raise ValueError("Apply the original Track A C pilot before adding refills")
    present = rows.keys() & refills.keys()
    if present and present != refills.keys():
        raise ValueError("Partial refill release")
    rank = max(w.frequency_rank for w in current.values())
    added, metadata = {}, {}
    for uid, c in refills.items():
        rank += 1
        word = c["word"]
        hint = c["hint"] or None
        metadata[uid] = {
            "ta35": "active", "review": C3,
            "lesson_card": {"cue": c["cue"], "hint": hint, "answers": c["answers"]},
        }
        added[uid] = dict(
            id=uid, language_code="es", target_word=word, reading=None,
            sense_tag=c["sense_tag"], pos=c["pos"], primary_english_gloss=c["cue"],
            context_hint=hint, accepted_answers=c["answers"], grapheme_count=len(word),
            effort_units=effort_units(word), frequency_rank=rank,
        )
        if present:
            row = rows[uid]
            if (any(row.source.get(k) != v for k, v in metadata[uid].items())
                    or any(getattr(row, k) != v for k, v in added[uid].items())):
                raise ValueError(f"Conflicting refill content {uid}")
    return bool(present), added, metadata


async def update(url, history, cards, apply, *, refills=None):
    engine = create_async_engine(url)
    try:
        async with AsyncSession(engine) as db:
            conn = await db.connection()
            tables = await conn.run_sync(lambda c: inspect(c).get_table_names())
            if "vocabulary" not in tables:
                raise ValueError(f"{make_url(url).database}: missing vocabulary table. "
                                 "Select a seeded V1 database. Leave empty test databases out.")
            if apply:
                await db.execute(
                    text("LOCK TABLE vocabulary IN SHARE ROW EXCLUSIVE MODE")
                )
            rows = await spanish_rows(db)
            if refills is None:
                done, added, metadata = project(rows, history, cards)
            else:
                done, added, metadata = project_extension(rows, history, cards, refills)
            version = (
                await db.scalar(text("SELECT version_num FROM alembic_version"))
                if "alembic_version" in tables
                else None
            )
            if (
                version not in (None, "7e19b27dc401", "a35e20261228", "a35f20261228", "a42026123101")
                or "user_word_progress" not in tables
            ):
                raise ValueError("Expected TA-3 database")
            if version in ("a35e20261228", "a35f20261228", "a42026123101") and "lesson_progress" not in tables:
                raise ValueError("Missing lesson table")
            if version in (None, "a35f20261228", "a42026123101"):
                columns = await conn.run_sync(lambda c: inspect(c).get_columns("review_logs")) if "review_logs" in tables else []
                if "receipt" not in {col["name"] for col in columns}:
                    raise ValueError("Missing review receipt column. Check migrations or recreate the disposable test schema.")
            print(
                make_url(url).database,
                version or "metadata-created",
                "already applied" if done else "ready",
            )
            if apply:
                if not version:
                    await conn.run_sync(
                        lambda c: LessonProgress.__table__.create(c, checkfirst=True)
                    )
                if not done:
                    for uid, w in rows.items():
                        if uid in metadata:
                            w.source = {**w.source, **metadata[uid]}
                    for uid, data in added.items():
                        db.add(Vocabulary(**data, source=metadata[uid]))
                await db.commit()
            return version
    finally:
        await engine.dispose()


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review_zip")
    parser.add_argument("--refills", metavar="C3_ZIP",
                        help="Extend an already applied C pilot with 84 learning cards")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--include-test", action="store_true",
                        help="Also update an independently seeded test database")
    args = parser.parse_args()
    review = read_review(args.review_zip)
    refills = read_refills(args.refills, *review) if args.refills else None
    if refills:
        print(f"Track A only: {len(refills)} refills, no Arena changes")
    cfg = get_settings()
    urls = [str(cfg.test_database_url), str(cfg.database_url)]
    if len({make_url(u).database for u in urls}) != 2:
        raise ValueError("Require two distinct local database names")
    if not args.include_test:
        urls = urls[1:]
    if any(make_url(u).host not in ("localhost", "127.0.0.1", "::1") for u in urls):
        raise ValueError("This review pilot is only for local PostgreSQL.")
    versions = [await update(u, *review, False, refills=refills) for u in urls]
    if args.apply:
        for url, version in zip(urls, versions):
            if version in ("7e19b27dc401", "a35e20261228"):
                subprocess.run(
                    [sys.executable, "-m", "alembic", "upgrade", "a35f20261228"],
                    env=dict(os.environ, DATABASE_URL=url),
                    check=True,
                )
            await update(url, *review, True, refills=refills)
            await update(url, *review, False, refills=refills)


if __name__ == "__main__":
    asyncio.run(main())
