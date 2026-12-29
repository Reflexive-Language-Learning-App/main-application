"""Synthetic fixtures only. Real C.3 archives are not required for CI."""
from random import Random
from types import SimpleNamespace
from uuid import uuid4
from zipfile import ZipFile

import pytest

from app.modules import content
from app.modules.reflex_arena import store, v2
from app.modules.reflex_arena.batches import Item, Pool
from extra_content import arena_v2, ta35


def test_manifest_and_report_pins(tmp_path):
    manifest = dict(v2.SOURCE, count=2000, snapshot_sha256=v2.SNAPSHOT)
    assert v2.is_release(manifest)
    for field in manifest:
        assert not v2.is_release({**manifest, field: "unexpected"})
    path = tmp_path / "fake.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("summary.json", '{"passed": true}')
    with pytest.raises(ValueError, match="accepted C.3 report"):
        arena_v2.inputs(None, None, path)


def test_equivalents_excluded_across_and_within_batches():
    members = [SimpleNamespace(word_id=uuid4(), primary_english_gloss=f"prompt {i // 2}",
                               pos="noun", context_hint=None) for i in range(600)]
    pool = Pool.prepare(Item(m.word_id, 5, str(i)) for i, m in enumerate(members))
    prompts = {m.word_id: m.primary_english_gloss for m in members}
    issued, seen = set(), set()
    for _ in range(3):
        batch = v2.draw_grouped(pool, Random(21), issued, members)
        for item in batch:
            assert prompts[item.word_id] not in seen
            seen.add(prompts[item.word_id])
            issued.add(item.word_id)
    assert len(seen) == 90
    with pytest.raises(ValueError, match="missing"):
        v2.draw_grouped(pool, Random(21), {uuid4()}, members)


def test_partial_arena_identity_set_rejected():
    uid = next(iter(ta35.arena_only_ids()))
    with pytest.raises(ValueError, match="Inconsistent Arena-only"):
        ta35.learning_rows({uid: SimpleNamespace()})


def fixture_word(index):
    target = f"entry{index}"
    return dict(id=content.make_word_id("es", target, None, "noun.1"),
                target_word=target, reading=None, sense_tag="noun.1", pos="noun",
                language_code="es", primary_english_gloss=f"item {index}", context_hint=None,
                accepted_answers=[target], effort_units=len(target), grapheme_count=len(target),
                frequency_rank=index + 1)


async def test_switch_preserves_frozen_versions_and_learning(db_session, monkeypatch):
    db = db_session
    words = [fixture_word(i) for i in range(100)]
    old = await store.seed(db, words, {"fixture": "old"})
    assert (await store.select_pool(db, "es", False)).id == old
    revised = [dict(w, primary_english_gloss="new " + w["primary_english_gloss"]) for w in words]
    source = {"fixture": "new"}
    # Substitute only the fixture snapshot pin, never the identity checks.
    pinned = store.snapshot(revised, source)[2]
    monkeypatch.setattr(store, "is_release", lambda manifest: manifest == pinned)
    new = await store.seed(db, revised, source, version=2)
    assert new != old
    assert new == await store.seed(db, revised, source, version=2)
    assert (await store.select_pool(db, "es", False)).id == new
    assert (await store.select_pool(db, "es", True)).id == old
    from app.modules.reflex_arena.routes import issue
    for pool_id, prefix in [(old, "item "), (new, "new item ")]:
        row = SimpleNamespace(session_id=uuid4(), pool_id=pool_id, batches=[])
        first = await issue(db, row, 0)
        assert first == await issue(db, row, 0)
        second = await issue(db, row, 1)
        assert all(w["prompt"].startswith(prefix) for w in first["words"] + second["words"])
        assert len({w["answer"] for w in first["words"] + second["words"]}) == 60
    learning = await content.learning_words(db, [w["id"] for w in words])
    assert all(w.primary_english_gloss.startswith("item ") for w in learning.values())
    with pytest.raises(ValueError, match="frozen pool differs"):
        await store.seed(db, words, source, version=2)


async def test_arena_only_not_in_learning_or_review(db_session):
    word = fixture_word(1)
    await content.ensure_words(db_session, [word], {"ta35": "arena_only"})
    ids = [word["id"]]
    assert not await content.reviewable(db_session, ids)
    assert not await content.active_ids(db_session, ids)
    assert not await content.available(db_session, "es")
    assert not await content.list_words(db_session, "es", limit=20, offset=0)
