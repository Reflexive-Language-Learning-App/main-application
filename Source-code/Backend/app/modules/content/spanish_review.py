"""Spanish pilot editorial intake and lexical ranking. No publication or writes."""
from collections import Counter
import csv
from hashlib import sha256
import json
import re

from .words import make_word_id

BASE = "87b2a5b04d465894f63e94e1768b8d49e00cd4a12ca364ff3fb94dbf7fb5ff89"
BLOCK = set("puto puta cagar carajo joder coger parir mamar salido".split())
# Only one proposed sense is tested per task. Preserve all alternatives offline.
CUES = {
    "partir": ("to split", "divide"), "tratar": ("to treat", "deal with"),
    "terminar": ("to finish", ""), "entrar": ("to enter", ""),
    "clase": ("class", "lesson"), "derecho": ("right", "direction"),
    "importar": ("to import", "trade"), "difícil": ("difficult", ""),
    "oportunidad": ("opportunity", ""), "callar": ("to be quiet", ""),
    "recurso": ("resource", ""), "cargar": ("to load", "cargo"),
    "tirar": ("to throw away", "discard"), "entregar": ("to hand over", ""),
    "niña": ("girl", "child"), "destacar": ("to highlight", "emphasize"),
    "reunir": ("to gather", "bring together"), "resolver": ("to solve", ""),
    "sueño": ("dream", "asleep"), "rato": ("a while", ""),
    "solicitar": ("to request", "formal"), "añadir": ("to add", "append, include"),
    "confiar": ("to trust", ""), "izquierdo": ("left", "direction"),
    "perro": ("dog", ""), "arribar": ("to arrive", ""),
    "poseer": ("to own / possess", ""), "dedo": ("finger", "hand"),
    "figurar": ("to be listed", ""), "dañar": ("to damage", ""),
    "caballero": ("gentleman", ""), "esforzar": ("to make an effort", "reflexive"),
    "regalar": ("to give", "as gift"), "rodear": ("to surround", ""),
    "navidad": ("Christmas", ""), "cuarto": ("room", "in house"),
    "abuela": ("grandmother", ""), "engañar": ("to deceive", ""),
    "tienda": ("shop / store", ""), "dificultad": ("difficulty", ""),
}


def read_inputs(base, decisions, index):
    v1 = json.loads((base / "candidate.json").read_bytes())
    digest = sha256(json.dumps(v1, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if digest != BASE or (index is not None and (
            index["kaikki"] != v1["manifest"]["kaikki_sha256"]
            or index["wordfreq"] != "3.1.1" or index["scale"] != 10**12)):
        raise ValueError("Wrong source or baseline")
    fixes = json.loads((base / "corrections-v2.json").read_bytes())
    if sha256(json.dumps(fixes, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != v1["manifest"]["corrections_sha256"]:
        raise ValueError("Unknown prior overrides")
    old = {w["id"]: w for w in v1["vocabulary"]}
    with decisions.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    rules = {r["Word UUID"]: r for r in rows}
    expected = Counter(Exclude=67, Investigate=12, Correct=40, Retain=5)
    if len(rules) != len(rows) or Counter(r["Decision"] for r in rows) != expected:
        raise ValueError("Expected December review with 124 unique decisions")
    for uid, r in rules.items():
        w = old[uid]
        if (int(r["Rank"]), r["Spanish"], r["POS"], r["v1 prompt"]) != (
                w["frequency_rank"], w["target_word"], w["pos"], w["primary_english_gloss"]):
            raise ValueError("Stale decision " + uid)
        if r["Decision"] == "Correct" and (r["Spanish"] not in CUES or not r["Preferred meaning"]):
            raise ValueError("Missing editorial proposal " + uid)
    return old, rules, {uid for uid, r in fixes.items() if r.get("exclude")}


def rank(index):
    """Order by unique-form evidence. Never divide ambiguous mass among heads."""
    scored = []
    for key in index["heads"]:
        forms = index["forms"].get(key, [])
        low = sum(n for _, n, count in forms if count == 1)
        upper = sum(n for _, n, _ in forms)
        scored.append((-low, key, upper))
    return {key: dict(rank=i, unique=-low, contested=upper + low)
            for i, (low, key, upper) in enumerate(sorted(scored), 1)}


def alternatives(index, key):
    """Only propose unmarked standalone glosses. Keep raw senses in the index."""
    for sense in index["heads"].get(key, []):
        if set(sense["tags"]) & {"obsolete", "archaic", "dated", "rare", "vulgar",
                                "derogatory", "slang", "offensive", "regional", "historical",
                                "figuratively", "informal", "dialectal", "colloquial"}:
            continue
        g = sense["glosses"][0].strip(" .")
        if re.search(r"\b(of|form|synonym|alternative|vulgar|slang|sexual|plural)\b|[()[\];]", g, re.I):
            continue
        if 1 < len(g) <= 28 and len(g.split()) <= 5:
            yield g, sense["ref"]


def proposed_id(word, pos, ordinal):
    return str(make_word_id("es", word, None, f"{pos}.{ordinal}"))


def catalogue(old, rules, prior, index):
    ranks = rank(index)
    existing = {w["target_word"] + "|" + w["pos"]: w for w in old.values()}
    for key in sorted(existing.keys() - ranks.keys()):
        # Preserve the V1 comparator even when a source record cannot be linked.
        ranks[key] = dict(rank=None, unique=0, contested=0)
    for key, score in ranks.items():
        word, pos = key.split("|")
        w = existing.get(key)
        uid = proposed_id(word, pos, 1)
        r = rules.get(uid, {})
        decision = r.get("Decision", "Baseline" if w else "Candidate")
        if word in BLOCK or uid in prior:
            decision = "Exclude"
        if decision in {"Investigate", "Exclude"}:
            continue
        if not w and (not score["unique"] or pos not in {"noun", "verb", "adj", "adv"}):
            continue
        source_ref = None
        if w:
            cue, hint = w["primary_english_gloss"], w["context_hint"] or ""
            answers = w["accepted_answers"]
        else:
            result = next(alternatives(index, key), None)
            if not result:
                continue
            cue, source_ref = result
            hint, answers = "", [word]
        target = word
        if decision == "Correct":
            cue, hint = CUES[word]
            answers = [word]
            if word == "esforzar":
                target = "esforzarse"
                answers = [target]
        if BLOCK.intersection(answers):
            raise ValueError("Excluded answer leaked into " + key)
        # IDs for corrections remain unresolved until sense mapping is approved.
        yield dict(key=key, word=target, pos=pos, cue=cue, hint=hint, answers=answers,
                   missing_evidence=key not in index["heads"],
                   original_id=uid if w else None, old_rank=w["frequency_rank"] if w else None,
                   decision=decision, evidence=source_ref, **score)


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, ensure_ascii=False, sort_keys=True, indent=2)
        out.write("\n")


def main():
    import argparse
    from pathlib import Path

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    p.add_argument("csv", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--index", type=Path)
    args = p.parse_args()
    index = json.loads(args.index.read_bytes()) if args.index else None
    old, rules, prior = read_inputs(args.base, args.csv, index)
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    scores = rank(index) if index else {}
    for uid, rule in rules.items():
        key = rule["Spanish"] + "|" + rule["POS"]
        score = scores.get(key, dict(rank=None, unique=None, contested=None))
        cue, hint = CUES[rule["Spanish"]] if rule["Decision"] == "Correct" else ("", "")
        rows.append(dict(rule, draft_cue=cue, draft_hint=hint, **score))
    write(args.out / "decisions.json", rows)
    print(Counter(r["Decision"] for r in rows))
    if index is None:
        print("Preflight only. No replacement, rank or sampling claims.")
        return
    data = list(catalogue(old, rules, prior, index))
    write(args.out / "catalogue.json", dict(
        baseline=BASE, status="DRAFT", decisions=rows, entries=data,
        index_sha256=sha256(args.index.read_bytes()).hexdigest(),
        csv_sha256=sha256(args.csv.read_bytes()).hexdigest()))
    print(len(data), "proposed catalogue entries, pending review")


if __name__ == "__main__":
    main()
