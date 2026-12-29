"""Synthetic reconciliation checks. No private archives or database required."""
from copy import deepcopy
from zipfile import ZipFile

import pytest

from app.modules.content import make_word_id
from extra_content.reconcile_spanish import plan, read


def card(word, cue, tag="noun.1", mapping="reuse", previous=""):
    uid = str(make_word_id("es", word, None, tag))
    return dict(word=word, cue=cue, hint="", answers=[word], family=word + "|noun",
                sense_tag=tag, proposed_id=uid, pos="noun", rank=1, mapping=mapping,
                original_id=uid if mapping == "reuse" else previous)


def release(*rows):
    return {"rows": list(rows), "history": []}


def test_learning_keeps_timed_exclusions_and_topic_order():
    hotel = card("hotel", "hotel")
    place = card("sitio", "site")
    refill = card("nube", "cloud", mapping="addition")
    ids = [hotel["proposed_id"], place["proposed_id"]]
    catalogue = {"travel": ("Travel", [], ids.copy()), "later": ("Later", [], [])}
    result = plan(release(hotel, place), release(place, refill), catalogue)
    assert result["topic_ids"] == {"travel": ids, "later": []}
    assert result["track_a_ids"] == ids + [refill["proposed_id"]]
    assert result["arena_ids"] == [ids[1], refill["proposed_id"]]
    assert result["retained_learning_only"] == [ids[0]]


def test_changed_sense_never_inherits_learning_membership():
    old = card("mal", "illness")
    new = card("mal", "evil", "noun.2", "new sense", old["proposed_id"])
    result = plan(release(old), release(new), {})
    assert result["track_a_ids"] == [old["proposed_id"]]
    assert result["arena_ids"] == [new["proposed_id"]]
    assert result["separate_senses"] == {new["proposed_id"]: old["proposed_id"]}
    assert not result["general_additions"]


def test_presentation_changes_preserve_both_answers():
    old = card("lugar", "place")
    new = dict(old, answers=["lugar", "sitio"])
    before = deepcopy((old, new))
    result = plan(release(old), release(new), {})
    change = result["presentation_differences"][old["proposed_id"]]
    assert change["fields"] == ["answers"]
    assert change["learning"]["answers"] == ["lugar"]
    assert change["timed"]["answers"] == ["lugar", "sitio"]
    assert (old, new) == before


def test_missing_topic_cannot_be_repaired_by_an_arena_addition():
    row = card("nube", "cloud", mapping="addition")
    with pytest.raises(ValueError, match="Missing original topic"):
        plan(release(), release(row), {"weather": ("Weather", [], [row["proposed_id"]])})


def test_held_sense_and_duplicate_ids_rejected():
    old = card("mal", "illness")
    data = release(old)
    data["history"] = [dict(original_id=old["proposed_id"], decision="Investigate")]
    with pytest.raises(ValueError, match="Held identity"):
        plan(data, data, {})
    with pytest.raises(ValueError, match="duplicate identity"):
        plan(release(old), release(old, old), {})


def test_wrong_release_rejected(tmp_path):
    path = tmp_path / "wrong.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("identity.json", "{}")
    with pytest.raises(ValueError, match="Unexpected release"):
        read(path, "0" * 64)
