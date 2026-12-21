"""Stage 3 uses small offline fixtures. Real acceptance runs via the seed command."""
import json
from pathlib import Path
from random import Random
from uuid import UUID

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.modules.content import make_word_id
from app.modules.content.models import Vocabulary
from app.modules.reflex_arena.batches import Item, Pool, build_batch, effort_units, simulate
from app.modules.reflex_arena.models import ArenaMember, ArenaPool
from app.modules.reflex_arena.spanish import prepare, rank
from app.modules.reflex_arena.store import load_pool, seed, snapshot


def head(word, gloss, pos="noun", **sense):
    return dict(word=word, pos=pos, senses=[dict(glosses=[gloss], **sense)])


def fixture():
    return [
        head("tener", "have", "verb"), head("ser", "be", "verb"),
        head("ir", "go", "verb"), head("vino", "wine"),
        head("venir", "come", "verb"), head("vacaciones", "vacation", tags=["plural-only"]),
        head("bajo", "low", "adj"), head("bajo", "bass"),
        head("de", "of"), head("Madrid", "Madrid", "name"), head("por qué", "why"),
        head("fue", "inflection", "verb", form_of=[{"word": "ir"}, {"word": "ser"}]),
        dict(word="tengo", pos="verb", form_of=[{"word": "tener"}]),
        dict(word="vino", pos="verb", form_of=[{"word": "venir"}]),
        head("buenas", "plural", "adj", form_of=[{"word": "bueno"}]),
    ]


def words():
    rows = fixture()
    data, _ = rank(rows, {r["word"]: 1 for r in rows})
    return prepare(data, {}, len(data))[0]


def test_identity():
    assert str(make_word_id("es", "tener", None, "verb.1")) == "be337cd2-8bd0-5e48-9522-9be5eb5780dc"
    assert make_word_id("es", "café", None, "noun.1") == make_word_id("es", "cafe\u0301", "", "noun.1")
    assert make_word_id("ja", "辛い", "からい", "adj.1") != make_word_id("ja", "辛い", "つらい", "adj.1")
    with pytest.raises(ValueError):
        make_word_id("es", "a|b", None, "noun.1")


def test_vectors():
    path = Path(__file__).parents[2] / "Frontend/src/lib/arena/fixtures/effort-vectors.json"
    for vector in json.loads(path.read_text(encoding="utf8")):
        assert effort_units(vector["typed"]) == vector["units"], vector


def test_mapping():
    data, stats = rank(fixture(), dict(tengo=10, tener=1, fue=8, vino=6, bajo=2,
                                      vacaciones=2, de=30, Madrid=30, buenas=3, **{"por qué": 15}))
    assert {key: mass for key, _, mass in data} == {
        ("tener", "verb"): 11, ("ser", "verb"): 4, ("ir", "verb"): 4,
        ("vino", "noun"): 3, ("venir", "verb"): 3, ("vacaciones", "noun"): 2,
        ("bajo", "noun"): 1, ("bajo", "adj"): 1}
    assert stats == {"ambiguous": 3, "unmapped_or_filtered": 4}


def test_hints_and_manual_corrections():
    entries = [head("banco", "bank (financial institution)"), head("orilla", "bank"),
               head("ribera", "bank")]
    ranked, _ = rank(entries, dict(banco=5, orilla=3, ribera=1))
    rows, review = prepare(ranked, {}, 3)
    assert rows[0]["context_hint"] == "finance"
    assert len(review) == 2
    uid = str(review[0]["id"])
    assert not prepare(ranked, {uid: {"hint": "river"}}, 3)[1]
    with pytest.raises(ValueError):
        prepare(ranked, {uid: {"hint": "one two three"}}, 3)
    assert not prepare(ranked, {uid: {"exclude": True}}, 2)[1]


def synthetic(n=2000):
    return Pool.prepare(Item(UUID(int=i), 3 + i % 8) for i in range(n))


def test_quota_and_replay():
    pool = synthetic()
    batch = build_batch(pool, Random(47), set())
    assert batch == build_batch(pool, Random(47), set())
    assert len(set(batch)) == 30
    for group in pool.bins:
        assert abs(len(set(batch).intersection(group)) - len(group) * 30 / 2000) < 1
    assert max(x.effort_units for x in pool.bins[0]) < min(x.effort_units for x in pool.bins[1])


def test_exhaustion():
    pool = synthetic(120)
    excluded = {x.word_id for x in pool.bins[0][4:]}
    batch = build_batch(pool, Random(1), excluded)
    assert len(set(batch)) == 30
    assert set(pool.bins[0][:4]) <= set(batch)
    assert not excluded.intersection(x.word_id for x in batch)
    with pytest.raises(ValueError):
        build_batch(pool, Random(1), excluded, 120)
    seen = set()
    for _ in range(4):
        seen.update(x.word_id for x in build_batch(pool, Random(9), seen))
    assert len(seen) == 120


def test_synthetic_simulation():
    assert simulate(synthetic())["passed"]


async def test_reseed_and_freeze(db_session):
    s, data = db_session, words()
    first = await seed(s, data, {"fixture": 1})
    assert first == await seed(s, words(), {"fixture": 1})
    assert await load_pool(s, first) == snapshot(data, {})[0]
    changed = [dict(data[0], context_hint="changed"), *data[1:]]
    with pytest.raises(ValueError, match="frozen"):
        await seed(s, changed, {"fixture": 1})
    second = await seed(s, changed, {"fixture": 2}, 2)
    assert second != first
    assert await s.scalar(select(func.count()).select_from(Vocabulary).where(
        Vocabulary.id.in_([w["id"] for w in data]))) == len(data)
    assert (await s.get(ArenaMember, (first, data[0]["id"]))).context_hint is None
    assert (await s.get(ArenaMember, (second, data[0]["id"]))).context_hint == "changed"
    with pytest.raises(IntegrityError):
        async with s.begin_nested():
            s.add(Vocabulary(**dict(data[0], id=UUID(int=1), source={})))
            await s.flush()
    assert (await s.get(ArenaPool, first)).pool_version == 1
