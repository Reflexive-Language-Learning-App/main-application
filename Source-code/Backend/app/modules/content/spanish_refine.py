"""Offline B.2 lexical evidence and editorial proposals. Never publish drafts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from .spanish_review import BLOCK, CUES, proposed_id, rank, read_inputs, write

INDEX = "a1c65ed2324d53ec602f7e603865017c3e3afab6bf75d4eea9c55f653bc92fc2"
CSV = "a55000d9f115cea4d3c54a9013b2fc625fe3fda6dc0ff734a9e676ccf4d217cb"
HOLD = set("mm et anti porno boy sexo sexual estúpido violar paja".split())
BAD = set("obsolete archaic dated rare vulgar derogatory offensive slang regional "
          "historical dialectal Internet abbreviation initialism acronym euphemistic "
          "profane pejorative slur misspelling uncommon obsolete-form".split())
UNSAFE = re.compile(
    r"\b(?:fuck\w*|shit\w*|porn\w*|sex\w*|stripper|cock|bitch|asshole|bastard|"
    r"prostitut\w*|whore|slut|penis|vagina|vulgar|offensive|obscene|erotic|"
    r"genitals?|intercourse|masturb\w*|orgasm\w*|nude|idiot|stupid|naked)\b", re.I)
REGION = {"Spain": "es-ES", "Mexico": "es-MX", "Argentina": "es-AR",
          "Chile": "es-CL", "Colombia": "es-CO", "Peru": "es-PE"}
# Draft preferences, keyed by sense family, never by spelling alone.
PREFER = {
    "conformar|verb": ("to settle for", "reflexive"),
    "atrever|verb": ("to dare", "reflexive"),
    "cuadro|noun": ("painting", "framed"),
    "extensión|noun": ("extension", "extent"),
    "concurso|noun": ("competition", "contest"),
    "presidente|noun": ("president", ""),
    "venir|verb": ("to come", ""),
    "nervioso|adj": ("nervous", ""), "oración|noun": ("sentence", "grammar"),
    "drama|noun": ("drama", "theatre"), "batería|noun": ("battery", "power"),
    "cartel|noun": ("poster", ""), "concentración|noun": ("concentration", "focus"),
    "lanzamiento|noun": ("launch", ""), "confundir|verb": ("to confuse", ""),
    "ejecución|noun": ("execution", "carrying out"),
    "quejarse|verb": ("to complain", ""), "ganar|verb": ("to win", ""),
    "posición|noun": ("position", "location"), "postura|noun": ("posture", "body"),
    "don|noun": ("title of respect", "before name"),
    "recientemente|adv": ("recently", ""), "anoche|adv": ("last night", ""),
}
REFLEXIVE = {"atrever|verb": "atreverse", "conformar|verb": "conformarse",
             "esforzar|verb": "esforzarse"}


def ranked(index):
    scores = rank(index)
    for key, row in scores.items():
        lemma = key.split("|")[0]
        # A contested spelling can vote only for its exact dictionary heads.
        # Keep the unallocated remainder unresolved, even if one head is held.
        credit = sum(mass // count for form, mass, count in index["forms"].get(key, [])
                     if form == lemma and count > 1)
        row.update(direct_credit=credit, score=row["unique"] + credit,
                   strict_rank=row.pop("rank"))
    for i, key in enumerate(sorted(scores, key=lambda k: (-scores[k]["score"], k)), 1):
        scores[key]["rank"] = i
    return scores


def suggestions(senses, pos):
    """Prefer plain, contemporary senses before shortening definitions."""
    options = []
    for n, sense in enumerate(senses):
        tags = set(sense["tags"])
        raw = sense["glosses"][-1]
        if tags & BAD or UNSAFE.search(raw) or re.search(
                r"\b(?:form|synonym|alternative|plural|variant|diminutive|abbreviation) of\b", raw, re.I):
            continue
        cue = " ".join(re.sub(r"\([^()]*\)", "", raw).strip(" .;,").split())
        if not cue or any(ch in cue for ch in "()[]"):
            continue
        if pos == "verb" and not cue.startswith("to "):
            continue
        marks = sorted(tags & (set(REGION) | {"figuratively", "colloquial", "informal",
                                              "relational", "reflexive", "literary"}))
        priority = (bool(marks), len(cue) > 60, n)
        options.append((priority, dict(cue=cue, ref=sense["ref"], tags=sorted(tags),
                                       regions=sorted(REGION[t] for t in tags if t in REGION),
                                       topics=sense.get("topics", []), flags=marks)))
    return [o for _, o in sorted(options, key=lambda pair: pair[0])]


def refine(old, rules, prior, index):
    scores = ranked(index)
    existing = {w["target_word"] + "|" + w["pos"]: w for w in old.values()}
    missing = existing.keys() - scores.keys()
    if missing:
        raise ValueError(f"Unlinked baseline entries: {sorted(missing)}")
    for key, score in scores.items():
        word, pos = key.split("|")
        uid = proposed_id(word, pos, 1)
        previous = existing.get(key, {})
        rule = rules.get(uid, {})
        action = rule.get("Decision", "Baseline" if previous else "Candidate")
        denied = word in BLOCK or uid in prior or action in {"Exclude", "Investigate"}
        choices = suggestions(index["heads"][key], pos) if not denied else []
        if not previous and (denied or not score["score"] or not choices):
            continue
        top = choices[0] if choices else {}
        independent = top.get("cue", "")
        cue, hint = independent, ""
        source = "dictionary"
        if action == "Correct":
            cue, hint = CUES[word]
            source = "decision proposal"
        elif action == "Retain":
            cue, hint = previous["primary_english_gloss"], previous["context_hint"] or ""
            source = "retain"
        elif key in PREFER and not denied:
            cue, hint = PREFER[key]
            source = "editorial proposal"
        elif previous and not denied:
            # Never silently transfer a learner meaning to a new dictionary sense.
            cue, hint = previous["primary_english_gloss"], previous["context_hint"] or ""
            source = "legacy comparator"
        target = REFLEXIVE.get(key, word)
        answers = (previous["accepted_answers"] if source in {"legacy comparator", "retain"}
                   else [target])
        hold = ""
        if denied:
            hold = "prior exclusion" if uid in prior else action
        elif word in HOLD or UNSAFE.search(cue) or (BLOCK | HOLD).intersection(answers):
            hold = "content policy"
        elif not choices and source != "editorial proposal":
            hold = "no eligible evidence"
        elif "reflexive" in top.get("tags", []) and not target.endswith("se") and not (
                {"transitive", "intransitive"} & set(top["tags"])):
            hold = "check reflexive form"
        yield dict(key=key, word=target, pos=pos, original_id=previous.get("id"),
                   old_rank=previous.get("frequency_rank"), old_cue=previous.get("primary_english_gloss"),
                   decision=action, independent=independent, cue=cue, hint=hint,
                   answers=answers, source=source, hold=hold, senses=choices, **score)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("base", "csv", "index", "out"):
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    for path, digest in [(args.index, INDEX), (args.csv, CSV)]:
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Expected original B.1 input: {path.name}")
    index = json.loads(args.index.read_bytes())
    old, rules, prior = read_inputs(args.base, args.csv, index)
    rows = sorted(refine(old, rules, prior, index), key=lambda w: w["rank"])
    args.out.mkdir(parents=True, exist_ok=False)
    write(args.out / "catalogue.json", dict(status="B2 REVIEW ONLY", index=INDEX,
                                            decisions=CSV, entries=rows))
    print(len(rows), "draft records including holds")


if __name__ == "__main__":
    main()
