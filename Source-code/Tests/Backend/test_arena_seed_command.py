"""Run the actual review workflow without downloading or publishing vocabulary."""
import json
import sys

import pytest

from app.modules.reflex_arena import seed as command
from app.modules.reflex_arena.spanish import rank


def test_stopword_surface_still_contributes_to_verb():
    rows = [{"word": "es", "pos": "verb", "form_of": [{"word": "ser"}]},
            {"word": "ser", "pos": "verb", "senses": [{"glosses": ["be"]}]}]
    assert rank(rows, {"es": 3, "ser": 1})[0] == [(("ser", "verb"), ("be", None), 4)]


def test_review_workflow(monkeypatch, tmp_path):
    def name(i):
        return "".join(chr(97 + (i // d) % 26) for d in (676, 26, 1)) + "x" * (1 + i % 5)

    path = tmp_path / "fixture.jsonl"
    out = tmp_path / "report"
    with path.open("w", encoding="utf8") as f:
        for i in range(2000):
            row = dict(word=name(i), pos="noun", senses=[dict(glosses=[f"meaning {i}"])])
            print(json.dumps(row), file=f)
    writes = []

    async def capture(words, source, pool_version):
        writes.append((len(words), source["kaikki_snapshot"], pool_version))
        return 42

    monkeypatch.setattr(command, "persist", capture)
    monkeypatch.setattr(command, "version", lambda _: "3.1.1")
    monkeypatch.setattr(command, "frequencies", lambda: ((name(i), 1 / (i + 1)) for i in range(2000)))
    monkeypatch.setattr(command, "simulate", lambda _: {"passed": True})
    argv = ["seed", str(path), "--snapshot", "test", "--out", str(out)]
    monkeypatch.setattr(sys, "argv", argv)
    command.main()
    review = json.loads((out / "review.json").read_text(encoding="utf8"))
    assert len(review["top100"]) == 100
    assert len(review["sample50"]) == 50
    assert all(w["frequency_rank"] > 100 for w in review["sample50"])
    assert not writes
    argv.extend(["--apply-reviewed", "stale"])
    with pytest.raises(SystemExit, match="changed"):
        command.main()
    assert not writes
    argv[-1] = review["review_sha256"]
    command.main()
    assert writes == [(2000, "test", 1)]
    monkeypatch.setattr(command, "simulate", lambda _: {"passed": False})
    with pytest.raises(SystemExit, match="simulation failed"):
        command.main()
    assert len(writes) == 1
