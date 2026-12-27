"""Build the offline C.2 timed selection and trace its differences from C."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from unicodedata import combining, normalize

from .spanish_identity import read_pool
from .spanish_review import proposed_id, write
from .spanish_screen import RESTRICT_SENSE, policy

SOURCE = "2969bf90e867cdf5e1766feaa2e4b20438fe7ee5aba80e8bf0d3dc26a0eabd58"
# Reserve C's trade reading of importar and the possible cycle sense of periodo.
SENSES = {"importar|verb": 3, "mayor|adj": 2, "mal|noun": 2, "reducir|verb": 2,
          "periodo|noun": 2, "cámara|noun": 2, "asistente|noun": 2}


def fold(text):
    """Audit only. Never used to match a learner's answer."""
    return "".join(c for c in normalize("NFD", text.casefold()) if not combining(c))


def fragments(rows):
    groups = defaultdict(list)
    for row in rows:
        for part in sorted({v.strip().casefold() for v in re.split("[,;/]", row["cue"])}):
            groups[part, row["pos"]].append(row)
    return {k: v for k, v in sorted(groups.items()) if len({tuple(r["answers"]) for r in v}) > 1}


def check(rows, ledger):
    ids, targets, prompts = set(), set(), {}
    old = {w["original_id"] for w in ledger}
    held = {w["original_id"] for w in ledger if w["decision"] in {"Exclude", "Investigate"}}
    for row in rows:
        uid, word, pos = row["proposed_id"], row["word"], row["pos"]
        answers, cue, hint = row["answers"], row["cue"], row["hint"]
        if uid in ids or (word, pos) in targets or uid in held or row["original_id"] in held:
            raise ValueError("Duplicate or held identity " + word)
        if uid in old and (row["mapping"] != "reuse" or row["original_id"] != uid):
            raise ValueError("Reserved identity " + word)
        ids.add(uid)
        targets.add((word, pos))
        if policy(word, cue, hint, answers) or row["family"] in RESTRICT_SENSE:
            raise ValueError("Restricted content " + word)
        if not cue or cue == "-" or len(cue) > 24 or ";" in cue or word not in answers:
            raise ValueError("Invalid prompt " + word)
        if answers != sorted(set(answers)) or any(
                y.startswith(x) for x in answers for y in answers if x != y):
            raise ValueError("Ambiguous completion " + word)
        tokens = re.findall(r"[a-z]+", fold(cue + " " + hint))
        hints = re.findall(r"[a-z]+", fold(hint))
        if any(fold(a) in tokens or any(len(t) >= 4 and fold(a).startswith(t[:4])
                                       for t in hints) for a in answers):
            raise ValueError("Answer leak " + word)
        key = (" ".join(cue.casefold().split()), pos, " ".join(hint.casefold().split()))
        if prompts.setdefault(key, answers) != answers:
            raise ValueError("Conflicting answers " + word)
    for key, group in fragments(rows).items():
        hints = {}
        for row in group:
            hint = row["hint"].strip().casefold()
            if not hint or hints.setdefault(hint, row["answers"]) != row["answers"]:
                raise ValueError("Unresolved fragment " + str(key))
    if len(ids) != 2000 or len(held) != 79:
        raise ValueError("Unexpected coverage")
    return len(prompts)


def export(path, rows):
    with path.open("x", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=sorted(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ", ".join(v) if isinstance(v, list) else v for k, v in row.items()})


def audit(groups, selected):
    for (cue, pos), group in groups.items():
        for before in group:
            after = selected.get(before["family"], {})
            yield dict(fragment=cue, pos=pos, family=before["family"], before=before["cue"],
                       previous_hint=before["hint"], previous_answers=before["answers"],
                       cue=after.get("cue", ""), hint=after.get("hint", ""),
                       answers=after.get("answers", []),
                       action="timed exclusion" if not after else
                       "shared answers" if len(after["answers"]) > 1 else
                       "distinguish" if after["hint"] else "single cue")


def build(source, pool, out):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Use the original C identity manifest")
    manifest = json.loads(raw)
    changes = json.loads(Path(__file__).with_name("es_timed.json").read_bytes())
    prompts = changes["prompts"]
    original, ledger = manifest["rows"], manifest["history"]
    reserved = {r["proposed_id"] for r in original} | {r["original_id"] for r in ledger}
    excluded, rows, additions = [], [], []
    for r in original:
        if fold(r["word"]) == fold(r["cue"]):
            reason = "exact" if r["identical_spelling"] else "accent only"
            excluded.append(dict(r, reason=reason))
        else:
            rows.append(r.copy())
    for r in read_pool(pool, "comparison"):
        if r["key"] not in changes["refill"]:
            continue
        uid = proposed_id(r["word"], r["pos"], 1)
        if r["original_id"] or r["hold"] or uid in reserved:
            raise ValueError("Not a fresh replacement " + r["key"])
        item = dict(word=r["word"], pos=r["pos"], family=r["key"], mapping="addition",
                    original_id="", proposed_id=uid, sense_tag=r["pos"] + ".1", rank=int(r["rank"]),
                    old_cue="", prior_cue=r["cue"], cue=r["cue"], hint=r["hint"],
                    answers=[r["word"]], identical_spelling=False)
        rows.append(item)
        additions.append(item)
    selected = {r["family"]: r for r in rows}
    if len(excluded) != 84 or len(additions) != 84 or not prompts.keys() <= selected.keys():
        raise ValueError("Unexpected membership")
    for family, (cue, hint, answers) in prompts.items():
        selected[family].update(cue=cue, hint=hint, answers=answers)
    for family, ordinal in SENSES.items():
        r = selected[family]
        uid = proposed_id(r["word"], r["pos"], ordinal)
        if uid in reserved:
            raise ValueError("Reserved sense " + family)
        r.update(proposed_id=uid, sense_tag=f"{r['pos']}.{ordinal}",
                 mapping="new sense" if r["original_id"] else "addition")
    tasks = check(rows, ledger)
    by_old = {r["original_id"]: r for r in rows if r["original_id"]}
    for item in ledger:
        candidate = by_old.get(item["original_id"])
        if candidate:
            item.update(disposition=candidate["mapping"], proposed_id=candidate["proposed_id"])
        elif item["proposed_id"]:
            item.update(disposition="timed exclusion", proposed_id="")
    before, after = fragments(original), fragments(rows)
    edits = [dict(selected[r["family"]], c_id=r["proposed_id"], c_cue=r["cue"],
                  c_hint=r["hint"], c_answers=r["answers"]) for r in original
             if r["family"] in selected and r != selected[r["family"]]]
    out.mkdir(parents=True, exist_ok=False)
    write(out / "identity.json", dict(status="TIMED REVIEW ONLY", rows=rows, history=ledger))
    for name, records in [("candidate", rows), ("history", ledger), ("timed_exclusions", excluded),
                          ("refill", additions), ("edits", edits), ("overlaps", list(audit(before, selected))),
                          ("hint_review", list(audit(after, selected)))]:
        export(out / (name + ".csv"), records)
    summary = dict(source=SOURCE, digest=sha256((out / "identity.json").read_bytes()).hexdigest(),
                   cards=len(rows), tasks=tasks, original_groups=len(before), hinted_groups=len(after),
                   excluded=len(excluded), replacements=len(additions), edits=len(edits),
                   new_senses=sorted(SENSES), acceptance="PENDING", editorial="PENDING")
    write(out / "summary.json", summary)
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "pool", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.source, args.pool, args.out)
