"""B.2 offline comparison. No publication, database writes or gameplay changes."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from random import Random

from .spanish import FUNCTION, WORD
from .spanish_pilot import controls, export, group, norm, SEED

# These identical tasks can share accepted spellings in a draft.
PAIRS = {frozenset(p.split()) for p in (
    "terminar acabar", "resolver solucionar", "añadir agregar", "llegar arribar")}
SKIP = set("cinco siete ocho ciento cuatro nueve diez once doce trece seis tres dos "
           "tanto cómo cuándo sino ante mil menos demás varios cierto".split())
REVIEW = {
    "fácil|adv": "prefix and adverb sense",
    "perro|adj": "secondary adjective",
    "parecer|noun": "check verb frequency",
    "violación|noun": "sensitive sense",
    "menudo|adj": "check phrase frequency",
}


def restriction(w):
    if w["hold"]:
        return w["hold"]
    if w["key"] in REVIEW:
        return REVIEW[w["key"]]
    if w["original_id"]:
        return ""
    word, cue = w["word"], w["cue"]
    if not w["unique"]:
        return "contested evidence only"
    if word in FUNCTION or word in SKIP or len(word) < 4 or not WORD.fullmatch(word):
        return "short or ambiguous candidate"
    if w["source"] == "dictionary":
        if (w["senses"][0]["flags"] and word not in {"atreverse", "conformarse"}) or (
                len(cue) > 26 or norm(cue) == word or "?" in cue
                or re.search(r"\b(?:letter|abbreviation|numeral|slang|symbol|dung|name of)\b", cue, re.I)):
            return "review definition"
    if w["pos"] == "verb" and not word.endswith(("ar", "er", "ir", "ír", "arse", "erse", "irse")):
        return "check lemma"
    return ""


def select(entries, refill):
    rows = []
    seen = set()
    tasks = defaultdict(set)
    answers = defaultdict(set)
    rejected = {}
    seq = sorted(entries, key=lambda w: not w["original_id"]) if refill else entries
    for w in seq:
        if len(rows) == 2000:
            break
        reason = restriction(w)
        key = norm(w["cue"]), w["pos"], norm(w["hint"])
        combined = answers[key] | set(w["answers"])
        if not reason and not w["original_id"] and w["word"] in seen:
            reason = "duplicate spelling"
        if not reason and any(x != y and norm(y).startswith(norm(x)) for x in combined for y in combined):
            reason = "prefix conflict"
        if not reason and tasks[key] and answers[key] != set(w["answers"]) and frozenset(combined) not in PAIRS:
            reason = "unreviewed cue collision"
        if reason:
            rejected[w["key"]] = reason
            continue
        rows.append(compact(w))
        tasks[key].add(w["word"])
        answers[key] = combined
        seen.add(w["word"])
    if len(rows) != 2000:
        raise ValueError("Insufficient eligible rows")
    group(rows)
    for w in rows:
        w["answers"] = w["proposed_answers"]
    return sorted(rows, key=lambda w: w["rank"]), rejected


def compact(w):
    evidence = w["senses"][0] if w["senses"] else {}
    return dict({k: v for k, v in w.items() if k != "senses"},
                independent_ref=evidence.get("ref", []),
                independent_tags=evidence.get("tags", []),
                independent_regions=evidence.get("regions", []))


def build(entries, out):
    if len({w["key"] for w in entries}) != len(entries):
        raise ValueError("Duplicate catalogue key")
    original = [w for w in entries if w["original_id"]]
    if len(original) != 2000:
        raise ValueError("Missing V1 baseline")
    # Reproduce B.1 strata by original identity, including later editorial holds.
    control = controls(original)
    fixed, rejected = select(entries, True)
    ranked, rank_rejections = select(entries, False)
    fixed_keys = {w["key"] for w in fixed}
    ranked_keys = {w["key"] for w in ranked}
    out.mkdir(parents=True, exist_ok=False)
    export(out / "refill.csv", fixed)
    export(out / "reranked.csv", ranked)
    export(out / "rank_changes.csv", [
        dict(key=w["key"], old_rank=w["old_rank"], strict_rank=w["strict_rank"],
             hybrid_rank=w["rank"], unique=w["unique"], direct_credit=w["direct_credit"],
             contested=w["contested"], refill=w["key"] in fixed_keys,
             reranked=w["key"] in ranked_keys,
             reason=rank_rejections.get(w["key"], "below cutoff" if w["key"] not in ranked_keys else ""))
        for w in entries if w["original_id"] or w["key"] in fixed_keys | ranked_keys])
    additions = [w for w in fixed if not w["original_id"]]
    export(out / "replacements.csv", additions)
    export(out / "decisions124.csv", [compact(w) for w in original if w["decision"] != "Baseline"])
    export(out / "holds.csv", [dict(key=w["key"], reason=rejected[w["key"]])
                               for w in original if w["key"] in rejected])
    export(out / "controls100.csv", [compact(w) for w in control])
    blind, key = [], []
    rng = Random(SEED)
    for i, w in enumerate(control, 1):
        flip = rng.randrange(2)
        pair = [w["old_cue"], w["independent"] or "[hold]"]
        blind.append(dict(number=i, word=w["word"], pos=w["pos"], A=pair[flip],
                          B=pair[1-flip], choice="", notes=""))
        key.append(dict(number=i, id=w["original_id"], original="AB"[flip]))
    export(out / "blind.csv", blind)
    export(out / "key.csv", key)
    summary = dict(status="REVIEW ONLY", seed=SEED, catalogue=len(entries),
                   replacements=len(additions), rerank_new=sum(not w["original_id"] for w in ranked),
                   rerank_difference=len(fixed_keys - ranked_keys),
                   controls_with_proposal=sum(bool(w["independent"]) for w in control),
                   changed_proposals=sum(bool(w["independent"]) and norm(w["independent"]) != norm(w["old_cue"]) for w in control),
                   refill_pos=dict(Counter(w["pos"] for w in fixed)),
                   equivalent_groups=len({w["group"] for w in fixed if w["needs_merge_review"]}))
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    data = json.loads(args.catalogue.read_bytes())
    if data.get("status") != "B2 REVIEW ONLY":
        parser.error("Expected B.2 draft")
    build(data["entries"], args.out)
