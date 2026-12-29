"""Track A eligibility, topic stability and append-only refill projection."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.modules import content
from app.modules.immersion import lessons
from extra_content import ta35


def test_extension_preserves_order_and_sense_ids():
    extended = content.topics("es", include_refills=True)
    original = content.topics("es")
    assert original.keys() == extended.keys()
    for key, (title, path, ids) in original.items():
        new_title, new_path, new_ids = extended[key]
        assert (new_title, new_path, new_ids[:len(ids)]) == (title, path, ids)
        assert len(new_ids) == len(set(new_ids))
    assert len({i for _, _, ids in original.values() for i in ids}) == 401
    assert len({i for _, _, ids in extended.values() for i in ids}) == 469
    assert content.make_word_id("es", "asistente", None, "noun.2") in extended["work"][2]
    assert content.make_word_id("es", "asistente", None, "noun.1") not in extended["work"][2]
    assert content.topics("en", include_refills=True) == {}


def test_inventory_only_shows_active_cards_and_keeps_one_shared_id(monkeypatch):
    cloud = content.make_word_id("es", "nube", None, "noun.1")
    eternal = content.make_word_id("es", "eterno", None, "adj.1")
    original = content.topics("es")
    previous = list({i for _, _, ids in original.values() for i in ids})
    db = SimpleNamespace(get=AsyncMock(return_value=None), scalars=AsyncMock(return_value=[]))
    active = AsyncMock(return_value=previous)
    monkeypatch.setattr(content, "available", active)
    user = uuid4()
    before, _, _ = asyncio.run(lessons.inventory(db, user, "es"))
    for key in original.keys() - {"common"}:
        assert before[key][2] == original[key][2]
    active.return_value = previous + [cloud, eternal]
    db.scalars.return_value = [cloud]
    after, seen, _ = asyncio.run(lessons.inventory(db, user, "es"))
    assert seen == {cloud}
    assert after["common"][2][-2:] == [cloud, eternal]
    assert {k for k, (_, _, ids) in after.items() if cloud in ids} == {"sky", "weather", "common"}
    assert all(eternal not in ids for k, (_, _, ids) in after.items() if k != "common")


def test_refill_projection_preserves_ranks_and_rejects_partial_or_changed_data(monkeypatch):
    original, first, second = uuid4(), uuid4(), uuid4()
    rows = {original: SimpleNamespace(frequency_rank=2124, source={"lesson_card": "unchanged"})}
    history = {original: {}}
    refills = {
        uid: dict(word=word, cue=cue, pos="noun", sense_tag="noun.1", answers=[word], hint="")
        for uid, word, cue in [(first, "nube", "cloud"), (second, "vaso", "drinking glass")]
    }

    def checked_base(current, history, cards):
        assert set(current) == {original}
        return True, {}, {}

    monkeypatch.setattr(ta35, "project", checked_base)
    done, additions, metadata = ta35.project_extension(rows, history, {}, refills)
    assert not done and set(additions) == set(metadata) == {first, second}
    assert [d["frequency_rank"] for d in additions.values()] == [2125, 2126]
    assert rows[original].source == {"lesson_card": "unchanged"}
    rows[first] = SimpleNamespace(**additions[first], source=metadata[first])
    with pytest.raises(ValueError, match="Partial"):
        ta35.project_extension(rows, history, {}, refills)
    rows[second] = SimpleNamespace(**additions[second], source=metadata[second])
    assert ta35.project_extension(rows, history, {}, refills)[0]
    rows[first].frequency_rank = 1
    with pytest.raises(ValueError, match="Conflicting"):
        ta35.project_extension(rows, history, {}, refills)


def test_refills_cannot_overwrite_existing_identity():
    uid = uuid4()
    with pytest.raises(ValueError, match="overwrite"):
        ta35.project_extension({}, {uid: {}}, {}, {uid: {}})
