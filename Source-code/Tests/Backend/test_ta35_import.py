"""Synthetic inputs only. Never connect to an operator's configured databases."""
import json
from hashlib import sha256
from uuid import uuid4
from zipfile import ZipFile

import pytest

from extra_content import ta35


def test_untrusted_manifest(tmp_path):
    path = tmp_path / "review.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("identity.json", "{}")
    with pytest.raises(ValueError, match="Expected original"):
        ta35.read_review(path)


def test_projection_preserves_original_and_detects_drift(monkeypatch):
    original, added = uuid4(), uuid4()
    row = ta35.Vocabulary(id=original, frequency_rank=1, source={}, primary_english_gloss="old")
    fields = {c.name: getattr(row, c.name) for c in row.__table__.columns if c.name != "source"}
    monkeypatch.setattr(ta35, "BASE", sha256(json.dumps([fields], sort_keys=True, default=str).encode()).hexdigest())
    history = {original: {"disposition": "new sense", "decision": "retire"}}
    cards = {added: dict(word="casa", rank=2, sense_tag="n.2", pos="noun", hint="",
                         original_id=str(original), answers=["casa"], cue="house")}
    rows = {original: row}
    done, additions, meta = ta35.project(rows, history, cards)
    assert not done and meta[original]["ta35"] == "retired"
    assert row.primary_english_gloss == "old" and additions[added]["frequency_rank"] == 1
    row.source = meta[original]
    rows[added] = ta35.Vocabulary(**additions[added], source=meta[added])
    assert ta35.project(rows, history, cards)[0]
    rows[added].primary_english_gloss = "unexpected"
    with pytest.raises(ValueError, match="Conflicting pilot content"):
        ta35.project(rows, history, cards)
