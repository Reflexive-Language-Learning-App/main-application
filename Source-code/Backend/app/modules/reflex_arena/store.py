"""Seed in a caller-owned transaction. Never delete or renumber shared words."""
from unicodedata import normalize

import hashlib
import json

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.modules.content.models import Vocabulary
from .batches import Item, Pool
from .models import ArenaMember, ArenaPool

FIELDS = ("target_word", "pos", "primary_english_gloss", "context_hint",
          "effort_units", "accepted_answers")


def checksum(value):
    data = json.dumps(value, default=str, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def snapshot(words, source):
    pool = Pool.prepare(Item(w["id"], w["effort_units"], normalize("NFC", w["target_word"]).casefold()) for w in words)
    bins = {item.word_id: i for i, group in enumerate(pool.bins) for item in group}
    members = [dict(word_id=w["id"], effort_bin=bins[w["id"]],
                    **{k: w[k] for k in FIELDS}) for w in words]
    manifest = dict(source, count=len(words), membership_sha256=checksum(
        sorted(str(w["id"]) for w in words)), snapshot_sha256=checksum(members))
    return pool, members, manifest


async def seed(session, words, source, version=1):
    if version < 1:
        raise ValueError("positive pool version required")
    pool, members, manifest = snapshot(words, source)
    existing = await session.scalar(select(ArenaPool).where(
        ArenaPool.language_code == "es", ArenaPool.pool_version == version))
    if existing is not None:
        if existing.manifest != manifest or existing.bin_edges != list(pool.edges):
            raise ValueError("frozen pool differs; use a new version")
        saved = (await session.scalars(select(ArenaMember).where(
            ArenaMember.pool_id == existing.id))).all()
        by_id = {m.word_id: m for m in saved}
        if len(saved) != len(members) or any(
            row["word_id"] not in by_id or any(
                getattr(by_id[row["word_id"]], k) != v for k, v in row.items())
            for row in members
        ):
            raise ValueError("frozen pool membership was modified")
        return existing.id

    # Keep learner edits and prior progress. Never silently repurpose a sense
    # because the order of dictionary senses changed between snapshots.
    current = (await session.scalars(select(Vocabulary).where(
        Vocabulary.id.in_([w["id"] for w in words])))).all()
    old = {w.id: w for w in current}
    for w in words:
        prior = old.get(w["id"])
        if prior and prior.primary_english_gloss != w["primary_english_gloss"]:
            raise ValueError(f"review changed sense before reuse: {w['id']}")
    await session.execute(insert(Vocabulary.__table__).on_conflict_do_nothing(
        index_elements=["id"]), [dict(w, source=source) for w in words])
    record = ArenaPool(language_code="es", pool_version=version,
                       bin_edges=list(pool.edges), manifest=manifest)
    session.add(record)
    await session.flush()
    await session.execute(insert(ArenaMember.__table__),
                          [dict(m, pool_id=record.id) for m in members])
    return record.id


async def load_pool(session, pool_id):
    rows = (await session.scalars(select(ArenaMember).where(
        ArenaMember.pool_id == pool_id).order_by(ArenaMember.word_id))).all()
    record = await session.get(ArenaPool, pool_id)
    if record is None or len(rows) != record.manifest["count"]:
        raise ValueError("missing or incomplete pool")
    groups = [[] for _ in range(len(record.bin_edges) + 1)]
    for row in rows:
        groups[row.effort_bin].append(Item(row.word_id, row.effort_units, normalize("NFC", row.target_word).casefold()))
    return Pool(tuple(tuple(sorted(g, key=lambda x: (x.effort_units, x.word_id)))
                      for g in groups), tuple(record.bin_edges))
