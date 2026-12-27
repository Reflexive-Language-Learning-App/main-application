"""Stage 4.5B.3: screen the fixed B.2 evidence without publishing any entries."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from unicodedata import normalize

from .spanish_refine import BLOCK, CSV, HOLD, INDEX, UNSAFE
from .spanish_review import write

B2 = "4daa9e09188e7dfb53336fb51aea9c2b3aa3d0cda3a02c9660f2743a14cfd60a"
RESTRICTED = BLOCK | HOLD | set(
    "putos putas coger cagar coño mierda polla verga pene vagina culo tetas follar "
    "pornografía prostituta cabrón cabrona gilipollas maricón pendejo idiota "
    "estúpida imbécil violación drogar".split())
ENGLISH = re.compile(
    r"\b(?:rape|rapist|genital\w*|nudit\w*|boobs?|breasts?|buttocks?|asshole|"
    r"slurs?|dick|moron|simpleton|madman|insane|fool|slave trade|trafficking|"
    r"to drug|crap|dumbass|masturb\w*|sluts?|whores?|erotica|nudity)\b", re.I)
TAGS = {"vulgar", "offensive", "derogatory", "pejorative", "obscene", "slur",
        "profane", "sexual", "sexuality", "pornography", "profanity"}
RESTRICT_SENSE = {"loco|noun", "loco|adj", "simple|noun", "trata|noun",
                  "indio|noun", "indio|adj"}
# These are Arena suitability decisions, independent of content moderation.
RECHECK = set(
    "estilar|verb vaya|noun jaja|noun carrero|noun noticiar|verb segundar|verb "
    "finar|verb papar|verb almo|adj romo|adj áfrico|adj candidatar|verb "
    "frontero|adj comido|adj grande|noun alta|noun dije|adj".split())
CUES = {
    "juego|noun": ("game", "play"),
    "ejecutar|verb": ("to run", "software"),
    "ampliar|verb": ("to expand", "enlarge"),
    "contemporáneo|adj": ("contemporary", ""),
    "ruta|noun": ("route", "journey"),
    "camino|noun": ("path", "way"),
    "seguro|adv": ("certainly", "assurance"),
    "seguramente|adv": ("probably", "likelihood"),
    "seguro|adj": ("safe", ""),
    "chica|noun": ("girl", "young woman"),
    "chico|noun": ("boy", "child"),
    "resultado|noun": ("result", ""),
    "capacidad|noun": ("capacity", "ability"),
    "ayuntamiento|noun": ("city council", ""),
    "deber|verb": ("to owe", "debt"),
    "medida|noun": ("measurement", ""),
    "ruido|noun": ("noise", ""),
    "vale|noun": ("voucher", ""),
    "incrementar|verb": ("to increase", "raise"),
    "hoy|adv": ("today", ""),
    "agregar|verb": ("to add", "append, include"),
    "conducir|verb": ("to drive", "vehicle"),
    "camión|noun": ("truck / lorry", ""),
    "apagar|verb": ("to switch off", "device"),
    "liberar|verb": ("to free", "release"),
    "sindicato|noun": ("trade union", ""),
}


def normalized(text):
    return " ".join(normalize("NFKC", text).casefold().split())


def policy(word, cue, hint, answers):
    for label, value in [("target", word), *(("answer", a) for a in answers)]:
        if set(re.findall(r"[^\W\d_]+", normalized(value))) & RESTRICTED:
            return "restricted " + label
    for label, value in [("cue", cue), ("hint", hint)]:
        text = normalized(value)
        if UNSAFE.search(text) or ENGLISH.search(text):
            return "restricted " + label
    return ""


def screen(row):
    if row["hold"]:
        return row["hold"]
    if row["key"] in RESTRICT_SENSE:
        return "sensitive sense"
    reason = policy(row["word"], row["cue"], row["hint"], row["answers"])
    if reason:
        return reason
    # Never inherit a label from an unrelated homograph. Screen evidence
    # for the proposed meaning and keep uncertain material outside the export.
    matches = [s for s in row["senses"] if normalized(s["cue"]) == normalized(row["cue"])]
    if matches and all(TAGS.intersection(normalized(t) for t in s["tags"] + s["topics"])
                       for s in matches):
        return "restricted sense label"
    return ""


def build(src, out):
    raw = src.read_bytes()
    if sha256(raw).hexdigest() != B2:
        raise ValueError("Expected the original B.2 catalogue. Rebuild with pinned inputs.")
    data = json.loads(raw)
    if (data["status"], data["index"], data["decisions"]) != ("B2 REVIEW ONLY", INDEX, CSV):
        raise ValueError("Unexpected review inputs")
    kept, held, changes = [], [], []
    for row in data["entries"]:
        reason = screen(row)
        if not reason and row["key"] in CUES:
            cue, hint = CUES[row["key"]]
            if (cue, hint) != (row["cue"], row["hint"]):
                changes.append(dict(key=row["key"], previous=row["cue"], proposed=cue, hint=hint))
                row.update(cue=cue, hint=hint, answers=[row["word"]])
        reason = reason or screen(row)
        if reason:
            held.append(dict(key=row["key"], original_id=row["original_id"], reason=reason))
            continue
        kept.append(dict(key=row["key"], word=row["word"], pos=row["pos"], cue=row["cue"],
                         hint=row["hint"], answers=row["answers"], rank=row["rank"],
                         original_id=row["original_id"], unique=row["unique"],
                         decision=row["decision"], source=row["source"],
                         hold="check unusual sense" if row["key"] in RECHECK else "",
                         senses=[{"flags": row["senses"][0]["flags"] if row["senses"] else []}]))
    counts = Counter(i["reason"] for i in held)
    if counts["Exclude"] != 67 or counts["Investigate"] != 12:
        raise ValueError("Disposition mismatch")
    out.mkdir(parents=True, exist_ok=False)
    write(out / "held.json", held)
    write(out / "edits.json", changes)
    write(out / "screened.json", dict(status="B3 REVIEW ONLY", entries=kept))
    print(len(kept), "screened draft rows", len(changes), "edits", counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.catalogue, args.out)
