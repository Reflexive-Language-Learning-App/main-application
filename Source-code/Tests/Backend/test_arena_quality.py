"""Regression coverage for the Spanish pilot quality pass."""
from copy import deepcopy
from uuid import UUID

import pytest

from app.modules.reflex_arena import import_snapshot as importer
from app.modules.reflex_arena.quality import quality_report
from app.modules.reflex_arena.spanish import prepare, prompt_flags, rank
from app.modules.reflex_arena.store import checksum, snapshot


def lexical(word, pos, gloss):
    return dict(word=word, pos=pos, senses=[dict(glosses=[gloss])])


@pytest.mark.parametrize("surface,tag,head", [
    ("una", "article", "unir"), ("como", "conj", "comer"),
    ("para", "prep", "parar"), ("entre", "prep", "entrar"),
    ("sobre", "prep", "sobrar"), ("pero", "conj", "perar"),
])
def test_function_mass_is_not_reassigned(surface, tag, head):
    rows = [lexical(head, "verb", "to act"),
            dict(word=surface, pos="verb", form_of=[{"word": head}]),
            lexical(surface, tag, "function")]
    audit = {}
    result, stats = rank(rows, {surface: 500, head: 2}, audit=audit)
    assert rank(reversed(rows), {surface: 500, head: 2}) == (result, stats)
    assert result[0][2] == 2
    assert stats["function_ambiguous"] == 1
    assert audit["excluded_forms"][0]["surface"] == surface


def test_sense_and_review_diagnostics():
    entries = [lexical("perar", "verb", "apheretic form of esperar"),
               lexical("banco", "noun", "bank (financial institution)")]
    audit = {}
    result, _ = rank(entries, {"perar": 30, "banco": 10}, audit=audit)
    assert len(result) == 1
    unused = []
    words, collisions = prepare(result, {"stale": {}}, 1, unused=unused)
    assert unused == ["stale"]
    report = quality_report(words, audit, [], unused, collisions)
    assert report["distribution"]["20"] == {"noun": 1}
    assert words[0]["primary_english_gloss"] == "bank"
    assert prompt_flags("one two three four five six seven")
    assert prompt_flags("x" * 41)


@pytest.fixture
def candidate():
    def name(i):
        return "pal" + "".join(chr(97 + (i // n) % 26) for n in (676, 26, 1))

    words, _ = prepare([((name(i), "noun"), (f"item {i}", None), 1)
                        for i in range(2000)], {})
    source = dict(pipeline=2, language="es", wordfreq="3.1.1", wordlist="large",
                  kaikki_snapshot="test", kaikki_sha256="a"*64, corrections_sha256="b"*64)
    _, members, manifest = snapshot(words, source)
    import json
    return json.loads(json.dumps(dict(pool_version=1, vocabulary=words, members=members,
                                      manifest=manifest), default=str))


def report(c):
    return dict(candidate_sha256=checksum(c), unresolved=0, unused=0, simulation={"passed": True})


def test_snapshot_approval_and_reconstruction(candidate, monkeypatch):
    monkeypatch.setattr(importer, "simulate", lambda _: {"passed": True})
    digest = checksum(candidate)
    rows, _, version = importer.verify(candidate, report(candidate), digest)
    assert isinstance(rows[0]["id"], UUID) and version == 1
    with pytest.raises(ValueError, match="unapproved"):
        importer.verify(candidate, report(candidate), "untrusted")
    for field, bad in (("id", "bad"), ("effort_units", 999), ("frequency_rank", 0)):
        changed = deepcopy(candidate)
        changed["vocabulary"][0][field] = bad
        with pytest.raises(ValueError, match="invalid vocabulary"):
            importer.verify(changed, report(changed), checksum(changed))
    candidate["members"][0]["effort_bin"] = 7
    with pytest.raises(ValueError, match="regenerated"):
        importer.verify(candidate, report(candidate), checksum(candidate))


def test_reject_unsuccessful_simulation(candidate, monkeypatch):
    monkeypatch.setattr(importer, "simulate", lambda _: {"passed": False})
    with pytest.raises(ValueError, match="simulation failed"):
        importer.verify(candidate, report(candidate), checksum(candidate))
