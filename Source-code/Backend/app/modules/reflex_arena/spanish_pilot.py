"""Arena review projection. Never generates an importable or approved pool."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re
from unicodedata import normalize

from .batches import effort_units
from .spanish import FUNCTION, WORD

SEED = 20261227


def norm(value):
    return " ".join(normalize("NFC", value).casefold().split())


def project(entries):
    # Keep existing eligible cards for the controlled comparison. Show the
    # unconstrained rerank separately so churn is visible before adopting it.
    chosen = [w for w in entries if w["original_id"]]
    if len(chosen) != 1921:
        raise ValueError("Expected 1,921 provisional V1 survivors")
    seen = {w["word"] for w in chosen}
    ranked = []
    for w in entries:
        word = w["word"]
        if not w["original_id"]:
            if (word in FUNCTION or not WORD.fullmatch(word)
                    or (w["pos"] == "verb" and not word.endswith(("ar", "er", "ir", "ír", "arse", "erse", "irse")))
                    or re.search(r"\b(fuck\w*|shit\w*|cock|slut|whore|sex|penis|vagina)\b", w["cue"], re.I)):
                continue
            if len(chosen) < 2000 and word not in seen:
                seen.add(word)
                chosen.append(w)
        ranked.append(w)
    if len(chosen) != 2000:
        raise ValueError("Insufficient eligible replacements")
    return sorted(chosen, key=lambda w: w["rank"] or float("inf")), ranked[:2000]


def controls(chosen):
    strata = defaultdict(list)
    for w in chosen:
        if w["decision"] == "Baseline":
            strata[w["pos"], (w["old_rank"] - 1) // 500].append(w)
    rng = Random(SEED)
    result = []
    # Proportional largest remainder, with at least one per populated cell.
    if sum(map(len, strata.values())) != 1876:
        raise ValueError("Unexpected control frame")
    counts = {k: 1 for k in strata}
    while sum(counts.values()) < 100:
        k = max(sorted(strata), key=lambda k: 100 * len(strata[k]) - 1876 * counts[k])
        counts[k] += 1
    for k in sorted(strata):
        result.extend(rng.sample(sorted(strata[k], key=lambda w: w["key"]), counts[k]))
    return result


def group(rows):
    cues = defaultdict(list)
    fragments = defaultdict(set)
    for w in rows:
        k = norm(w["cue"]), w["pos"], norm(w["hint"])
        cues[k].append(w)
        for part in re.split(r"[,;/]", k[0]):
            fragments[part.strip(), k[1]].add(w["key"])
    for k, same in cues.items():
        proposed = sorted({a for w in same for a in w["answers"]})
        for w in same:
            w["group"] = sha256(json.dumps(k).encode()).hexdigest()[:16]
            w["proposed_answers"] = proposed
            w["overlap"] = sorted(set.union(*(
                fragments[p.strip(), k[1]] for p in re.split(r"[,;/]", k[0])
            )) - {w["key"]})
            w["effort"] = effort_units(w["word"])
            w["needs_merge_review"] = len({tuple(x["answers"]) for x in same}) > 1


def export(path, rows):
    fields = list(rows[0])
    with path.open("x", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(fields)
        for row in rows:
            values = []
            for field in fields:
                v = row[field]
                if isinstance(v, list):
                    v = json.dumps(v, ensure_ascii=False)
                if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")):
                    v = "'" + v
                values.append(v)
            writer.writerow(values)


def build(data, out):
    if data["status"] != "DRAFT":
        raise ValueError("Expected a draft")
    chosen, reranked = project(data["entries"])
    group(chosen)
    sample = controls(chosen)
    additions = [w for w in chosen if not w["original_id"]]
    by_id = {w["original_id"]: w for w in chosen if w["original_id"]}
    if len(by_id) != 1921 or len(additions) != 79:
        raise ValueError("Duplicate or missing survivors")
    decision_rows = []
    for r in data["decisions"]:
        w = by_id.get(r["Word UUID"])
        if bool(w) != (r["Decision"] in {"Correct", "Retain"}):
            raise ValueError("Disposition mismatch")
        if r["Flagged as"] != "outside 117":
            decision_rows.append(dict(**r, proposal=w["cue"] if w else "",
                                      hint=w["hint"] if w else "",
                                      target=w["word"] if w else "",
                                      conflicts=w["overlap"] if w else []))
    if len(decision_rows) != 117:
        raise ValueError("Wrong pilot cohort")
    out.mkdir(parents=True, exist_ok=False)
    export(out / "pilot117.csv", decision_rows)
    export(out / "controls100.csv", sample)
    export(out / "replacements79.csv", additions)
    export(out / "provisional2000.csv", chosen)
    export(out / "rerank2000.csv", [{k: w[k] for k in
           ("key", "word", "pos", "cue", "rank", "unique", "contested", "old_rank")}
           for w in reranked])
    summary = dict(status="REVIEW ONLY", seed=SEED, source=data["index_sha256"],
                   decisions=data["csv_sha256"], replacements=len(additions),
                   rerank_new=sum(not w["original_id"] for w in reranked),
                   cue_groups_requiring_review=len({w["group"] for w in chosen if w["needs_merge_review"]}))
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("catalogue", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    build(json.loads(args.catalogue.read_bytes()), args.out)
