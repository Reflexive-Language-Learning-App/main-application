"""Offline Spanish seed. Default mode writes review artifacts only."""
import argparse
import asyncio
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
from random import Random

from .batches import simulate
from .quality import quality_report
from .spanish import WORD, prepare, rank
from .store import checksum, seed, snapshot


def frequencies():
    from wordfreq import iter_wordlist, word_frequency
    for word in iter_wordlist("es", wordlist="large"):
        if WORD.fullmatch(word):
            yield word, word_frequency(word, "es", wordlist="large")


def records(path, digest):
    with path.open("rb") as stream:
        for line in stream:
            digest.update(line)
            if line.strip():
                yield json.loads(line)


def write(path, value):
    path.write_text(json.dumps(value, default=str, ensure_ascii=False, indent=2)
                    + "\n", encoding="utf-8")


async def persist(words, source, pool_version):
    from app.core.db import async_session_maker, engine
    try:
        async with async_session_maker.begin() as session:
            return await seed(session, words, source, pool_version)
    finally:
        await engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kaikki", type=Path, help="Spanish JSONL from English Wiktionary")
    parser.add_argument("--snapshot", required=True, help="Kaikki source date or release ID")
    parser.add_argument("--corrections", type=Path)
    parser.add_argument("--compare", type=Path, help="prior candidate.json for ranking comparison")
    parser.add_argument("--pool-version", type=int, default=1)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--apply-reviewed", metavar="REVIEW_SHA256",
                        help="write only if this exact candidate passed review")
    args = parser.parse_args()
    if args.pool_version < 1:
        parser.error("pool version must be positive")
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    outputs = [(out / name).resolve()
               for name in ("review.json", "candidate.json", "validation.json", "quality-report.json")]
    if any(p and p.resolve() in outputs for p in (args.kaikki, args.corrections, args.compare)):
        parser.error("keep inputs separate from output files")
    fixes = json.loads(args.corrections.read_text(encoding="utf-8-sig")) if args.corrections else {}
    if version("wordfreq") != "3.1.1":
        parser.error("install the pinned seed extra")
    digest = hashlib.sha256()
    audit, unused = {}, []
    ranked, stats = rank(records(args.kaikki, digest), dict(frequencies()), audit=audit)
    words, unresolved = prepare(ranked, fixes, unused=unused)
    previous = (json.loads(args.compare.read_text(encoding="utf-8-sig"))["vocabulary"]
                if args.compare else [])
    quality = quality_report(words, audit, previous, unused, unresolved)
    quality["manual_exclusions"] = [k for k, v in fixes.items() if v.get("exclude")]
    write(out / "quality-report.json", quality)
    source = dict(pipeline=2, language="es", wordfreq=version("wordfreq"),
                  wordlist="large", kaikki_snapshot=args.snapshot,
                  kaikki_sha256=digest.hexdigest(), corrections_sha256=checksum(fixes))
    pool, members, manifest = snapshot(words, source)
    candidate = dict(pool_version=args.pool_version, manifest=manifest, vocabulary=words, members=members)
    review = dict(pool_version=args.pool_version, manifest=manifest, candidate_sha256=checksum(candidate),
                  bin_edges=pool.edges, stats=stats, unresolved=unresolved,
                  top100=words[:100], sample50=Random(20261220).sample(words[100:], 50))
    token = checksum(review)
    write(out / "review.json", dict(review, review_sha256=token))
    write(out / "candidate.json", candidate)
    report = dict(review_sha256=token, candidate_sha256=checksum(candidate),
                  unresolved=len(unresolved), unused=len(unused), applied=False)
    write(out / "validation.json", report)
    if unused:
        raise SystemExit("reconcile unused_correction_ids in quality-report.json")
    if unresolved:
        raise SystemExit(f"{len(unresolved)} ambiguous entries; correct review.json items via --corrections")
    report["simulation"] = simulate(pool)
    write(out / "validation.json", report)
    if not report["simulation"]["passed"]:
        raise SystemExit("simulation failed; see validation.json")
    if args.apply_reviewed is None:
        print(f"Review top100 and sample50, then supply --apply-reviewed {token}")
        return
    if args.apply_reviewed != token:
        raise SystemExit("candidate changed; review again")
    report["pool_id"] = asyncio.run(persist(words, source, args.pool_version))
    report["applied"] = True
    write(out / "validation.json", report)
    print(f"Verified pool {report['pool_id']}")


if __name__ == "__main__":
    main()
