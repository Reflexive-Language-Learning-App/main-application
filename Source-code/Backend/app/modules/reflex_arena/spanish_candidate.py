"""Offline B.3 selection. Drafts use comparison keys, never live vocabulary IDs."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from .batches import Item, Pool, build_batch, simulate
from .spanish_compare import select
from .spanish_pilot import export, norm

SCREENED = "8914c1196fdc546dab4fef7c459621021325ddddc3fdefcf44828856747bc3af"


def candidate(entries, refill):
    rows, rejected = select(entries, refill)
    permitted = {a for w in entries if not w["hold"] for a in w["answers"]}
    tasks = {}
    for w in rows:
        answers = {norm(a) for a in w["answers"]}
        if (not set(w["answers"]) <= permitted or norm(w["word"]) not in answers
                or any(a != b and b.startswith(a) for a in answers for b in answers)):
            raise ValueError("Invalid alternatives " + w["key"])
        if tasks.setdefault(w["group"], answers) != answers:
            raise ValueError("Inconsistent task " + w["key"])
    if len({(w["word"], w["pos"]) for w in rows}) != 2000:
        raise ValueError("Duplicate targets")
    return rows, rejected


def audit(rows):
    # Existing production algorithm, using deterministic family keys in place of
    # unpublished IDs. This measures spelling exclusion only.
    pool = Pool.prepare(Item(w["key"], w["effort"], norm(w["word"])) for w in rows)
    result = simulate(pool)
    if not result["passed"]:
        raise ValueError(f"Batch gate failed: {result}")
    return result


def session_preview(rows):
    # Offline group guard for the subsequent sampler implementation.
    # Re-draw a batch if identical questions occur within it.
    tasks = defaultdict(set)
    for w in rows:
        tasks[w["group"]].add(w["key"])
    pool = Pool.prepare(Item(w["key"], w["effort"], norm(w["word"])) for w in rows)
    group = {w["key"]: w["group"] for w in rows}
    rng = Random(20261227)
    retries = 0
    for _ in range(100):
        blocked, seen = set(), set()
        for _ in range(8):
            for _ in range(100):
                batch = build_batch(pool, rng, blocked)
                identifiers = {group[i.word_id] for i in batch}
                if len(identifiers) == 30:
                    break
                retries += 1
            else:
                raise ValueError("Repeated equivalent tasks")
            for item in batch:
                if item.word_id in blocked or item.spelling in seen:
                    raise ValueError("Repeated spelling or task")
                seen.add(item.spelling)
                blocked.update(tasks[group[item.word_id]])
    return dict(sessions=100, batches_per_session=8, redraws=retries)


def review(src, out):
    raw = src.read_bytes()
    if sha256(raw).hexdigest() != SCREENED:
        raise ValueError("Use the matching screened B.3 draft")
    entries = json.loads(raw)["entries"]
    selected, rejected = candidate(entries, True)
    comparison, _ = candidate(entries, False)
    diagnostic = audit(selected)
    preview = session_preview(selected)
    new = [w for w in selected if not w["original_id"]]
    old = {w["key"] for w in selected}
    groups = Counter(w["group"] for w in selected)
    summary = dict(status="OFFLINE REVIEW ONLY", selected=len(selected),
                   replacements=len(new), pos=dict(Counter(w["pos"] for w in selected)),
                   comparison_only=sum(w["key"] not in old for w in comparison),
                   distinct_tasks=len(groups), unique_spellings=len({w["word"] for w in selected}),
                   batch_diagnostic=diagnostic, group_preview=preview)
    out.mkdir(parents=True, exist_ok=False)
    export(out / "candidate.csv", selected)
    export(out / "comparison.csv", comparison)
    export(out / "additions.csv", new)
    export(out / "equivalent.csv", [w for w in selected if groups[w["group"]] > 1])
    export(out / "arena_holds.csv", [dict(key=w["key"], reason=rejected[w["key"]])
                                    for w in entries if w["original_id"] and w["key"] in rejected])
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("screened", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    review(args.screened, args.out)
