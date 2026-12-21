"""Verify a reviewed Spanish snapshot offline, then optionally seed atomically."""
import argparse
import asyncio
import json
from pathlib import Path

from app.modules.content import make_word_id
from .batches import effort_units, simulate
from .seed import persist
from .spanish import POS, WORD
from .store import checksum, snapshot


def verify(candidate, report, approved_digest):
    if (checksum(candidate) != approved_digest or report.get("candidate_sha256") != approved_digest
            or report.get("unresolved") != 0 or report.get("unused") != 0
            or report.get("simulation", {}).get("passed") is not True):
        raise ValueError("unapproved candidate or unsuccessful validation")
    version = candidate["pool_version"]
    words = candidate["vocabulary"]
    manifest = candidate["manifest"]
    if (type(version) is not int or version < 1 or len(words) != 2000
            or manifest["language"] != "es" or manifest["pipeline"] != 2):
        raise ValueError("expected a Spanish Stage 3 pipeline 2 snapshot")
    checked, prompts = [], {}
    for rank, row in enumerate(words, 1):
        word, pos = row["target_word"], row["pos"]
        uid = make_word_id("es", word, None, pos + ".1")
        answers = row["accepted_answers"]
        hint = row["context_hint"]
        gloss = row["primary_english_gloss"]
        if (not WORD.fullmatch(word) or pos not in POS or row["language_code"] != "es"
                or row["reading"] is not None or row["sense_tag"] != pos + ".1"
                or str(uid) != row["id"] or row["frequency_rank"] != rank
                or len(word) != row["grapheme_count"] or effort_units(word) != row["effort_units"]
                or not isinstance(answers, list) or word not in answers
                or answers != sorted(set(answers)) or not all(WORD.fullmatch(a) for a in answers)
                or not gloss.strip() or (hint is not None and (
                    not hint.strip() or len(hint) > 20 or len(hint.split()) > 2))):
            raise ValueError(f"invalid vocabulary entry at rank {rank}")
        key = gloss.casefold(), pos, (hint or "").casefold()
        if prompts.setdefault(key, answers) != answers:
            raise ValueError("ambiguous prompt")
        checked.append(dict(row, id=uid))
    source = {k: manifest[k] for k in ("pipeline", "language", "wordfreq", "wordlist",
                                      "kaikki_snapshot", "kaikki_sha256", "corrections_sha256")}
    pool, members, rebuilt = snapshot(checked, source)
    if rebuilt != manifest or checksum(members) != checksum(candidate["members"]):
        raise ValueError("snapshot does not match regenerated members")
    result = simulate(pool)
    if not result["passed"]:
        raise ValueError("independent simulation failed")
    return checked, source, version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--approved-sha256", required=True, help="digest from the reviewer")
    parser.add_argument("--apply", action="store_true", help="write to configured database")
    args = parser.parse_args()
    candidate = json.loads(args.file.read_text(encoding="utf8"))
    validation = json.loads(args.validation.read_text(encoding="utf8"))
    inputs = verify(candidate, validation, args.approved_sha256)
    print("Verified 2,000 Spanish entries and 100,000 simulated batches")
    if args.apply:
        print("Verified database pool", asyncio.run(persist(*inputs)))


if __name__ == "__main__":
    main()
