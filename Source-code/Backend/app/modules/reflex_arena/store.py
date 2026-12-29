"""Seed in a caller-owned transaction. Never delete or renumber shared words."""
from unicodedata import normalize

import hashlib
import json

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.modules.content import ensure_words, get_words, make_word_id
from .batches import Item, Pool, build_batch
from .v2 import draw_grouped, is_release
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

    if version == 2 and is_release(manifest):
        # Only the pinned release may use editorial cues over existing Content IDs.
        # Never send these cues to the shared vocabulary writer.
        shared = await get_words(session, [w["id"] for w in words])
        for w in words:
            old = shared.get(w["id"])
            if (not old or old.language_code != "es" or old.target_word != w["target_word"]
                    or old.pos != w["pos"] or make_word_id(
                        "es", old.target_word, old.reading, w["sense_tag"]) != old.id):
                raise ValueError("Unexpected Content identity")
    else:
        await ensure_words(session, words, source)
    record = ArenaPool(language_code="es", pool_version=version,
                       bin_edges=list(pool.edges), manifest=manifest)
    session.add(record)
    await session.flush()
    await session.execute(insert(ArenaMember.__table__),
                          [dict(m, pool_id=record.id) for m in members])
    return record.id


async def select_pool(session, language, force_v1):
    versions = (1,) if force_v1 else (1, 2)
    candidates = await session.scalars(select(ArenaPool).where(
        ArenaPool.language_code == language, ArenaPool.pool_version.in_(versions)
    ).order_by(ArenaPool.pool_version.desc()))
    for pool in candidates:
        if pool.pool_version == 1 or is_release(pool.manifest):
            return pool
    return None


async def _load(session, pool_id):
    rows = (await session.scalars(select(ArenaMember).where(
        ArenaMember.pool_id == pool_id).order_by(ArenaMember.word_id))).all()
    record = await session.get(ArenaPool, pool_id)
    if record is None or len(rows) != record.manifest["count"]:
        raise ValueError("missing or incomplete pool")
    groups = [[] for _ in range(len(record.bin_edges) + 1)]
    for row in rows:
        groups[row.effort_bin].append(Item(row.word_id, row.effort_units, normalize("NFC", row.target_word).casefold()))
    pool = Pool(tuple(tuple(sorted(g, key=lambda x: (x.effort_units, x.word_id)))
                      for g in groups), tuple(record.bin_edges))
    return pool, rows, record


async def load_pool(session, pool_id):
    return (await _load(session, pool_id))[0]


async def session_batch(session, pool_id, rng, issued):
    pool, rows, record = await _load(session, pool_id)
    if record.pool_version == 2:
        if not is_release(record.manifest):
            raise ValueError("Unrecognized pool version")
        return draw_grouped(pool, rng, issued, rows)
    return build_batch(pool, rng, issued)
