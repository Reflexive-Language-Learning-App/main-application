"""Evaluate a proposed identity manifest. Never import or activate it."""
import sys


def offline(event, args):
    if event.startswith(("socket.", "subprocess.", "os.system", "os.spawn")):
        raise RuntimeError("Offline acceptance blocked " + event)


if __name__ == "__main__":
    sys.addaudithook(offline)

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from uuid import UUID

from .batches import Item, Pool, build_batch, effort_units, simulate
from .spanish_reports import export, norm

DIGEST = "2969bf90e867cdf5e1766feaa2e4b20438fe7ee5aba80e8bf0d3dc26a0eabd58"


TIMED_DIGEST = "04a5e7e9a8479612547c679a3037157f291c718e2c33a532ac2c1ead161ed596"


def evaluate(rows):
    tasks = defaultdict(set)
    by_id = {}
    for row in rows:
        uid = UUID(row["proposed_id"])
        task = (norm(row["cue"]), row["pos"], norm(row["hint"]))
        tasks[task].add(uid)
        by_id[uid] = task
        row["effort"] = effort_units(row["word"])
    pool = Pool.prepare(Item(UUID(w["proposed_id"]), w["effort"], norm(w["word"])) for w in rows)
    standard = simulate(pool)
    seed = 20261220
    rng = Random(seed)
    redraws = 0

    def draw(blocked):
        nonlocal redraws
        for _ in range(100):
            batch = build_batch(pool, rng, blocked)
            if len({by_id[item.word_id] for item in batch}) == len(batch):
                return batch
            redraws += 1
        raise ValueError("Too many retries")

    hits = Counter()
    totals = []
    for _ in range(100_000):
        batch = draw(())
        hits.update(i.word_id for i in batch)
        totals.append(sum(i.effort_units for i in batch))
    counts = [hits[k] for k in by_id]
    total = sum(totals)
    within = sum(abs(t * len(totals) - total) * 10 <= total for t in totals)
    metrics = dict(seed=seed, runs=len(totals), minimum=min(counts), maximum=max(counts),
                   exposure_failures=sum(not 1350 <= x <= 1650 for x in counts),
                   fraction_within=within / len(totals), redraws=redraws)
    for _ in range(100):
        blocked, seen = set(), set()
        for _ in range(8):
            for item in draw(blocked):
                if item.word_id in blocked or item.spelling in seen:
                    raise ValueError("Duplicate task or spelling")
                blocked.update(tasks[by_id[item.word_id]])
                seen.add(item.spelling)
    for w in rows:
        uid = UUID(w["proposed_id"])
        w["equivalent_count"] = len(tasks[by_id[uid]])
        w["exposure"] = hits[uid]
    return dict(standard=standard, grouped=metrics, sessions=100, batches_per_session=8,
                tasks=len(tasks), passed=standard["passed"] and not metrics["exposure_failures"]
                and within >= 95000)


def report(path, out):
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    if digest not in (DIGEST, TIMED_DIGEST):
        raise ValueError("Unexpected identity manifest")
    manifest = json.loads(raw)
    rows = manifest["rows"]
    results = evaluate(rows)
    results.update(status="EDITORIAL REVIEW REQUIRED", identity_digest=digest,
                   mapping=dict(Counter(w["mapping"] for w in rows)),
                   direct_matches=sum(w["identical_spelling"] for w in rows))
    out.mkdir(parents=True, exist_ok=False)
    export(out / "candidate.csv", rows)
    export(out / "history.csv", manifest["history"])
    export(out / "sense_changes.csv", [w for w in rows if w["mapping"] in {"new sense", "new lemma"}])
    export(out / "additions.csv", [w for w in rows if w["mapping"] == "addition"])
    export(out / "edited.csv", [w for w in rows if w["cue"] != w["prior_cue"]])
    export(out / "shared.csv", [w for w in rows if w["equivalent_count"] > 1])
    direct = [w for w in rows if w["identical_spelling"]]
    if direct:
        export(out / "direct_matches.csv", direct)
    (out / "summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(results)
    if not results["passed"]:
        raise SystemExit("Candidate failed fairness gates")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    report(args.manifest, args.out)
