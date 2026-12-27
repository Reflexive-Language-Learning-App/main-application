"""Stage 4.5C. Propose a frozen mapping, without writing to the application."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from unicodedata import normalize

from .spanish_review import read_inputs, proposed_id, write
from .spanish_screen import policy, RESTRICT_SENSE
from .spanish_refine import CSV

FILES = {
    "candidate": "b323407ceae8199e050a4293b2f09830225b886ca3ca11649706a0a8850f1fa2",
    "comparison": "c4b296307b8cc4f6bf84413d0e395fb5a678c1eeb5a32d394733bd37e637d887",
}
FILL = "calcular entrenador azúcar llave reloj camiseta bicicleta playa cocina bebé arroz".split()
# Pin decisions by original Spanish family. No new ID for a mere change of wording.
NEW = set("""
terminar|verb entrar|verb ganar|verb juego|noun importar|verb difícil|adj oportunidad|noun
recurso|noun niña|noun destacar|verb derecho|adj tirar|verb reunir|verb resolver|verb
entregar|verb sueño|noun solicitar|verb confiar|verb ruta|noun poseer|verb dedo|noun
rodear|verb seguramente|adv abuela|noun cuarto|noun don|noun dificultad|noun
engañar|verb perro|noun caballero|noun callar|verb regalar|verb tienda|noun
navidad|noun dañar|verb izquierdo|adj arribar|verb alcanzar|verb ubicar|verb
""".split())
# Explicit equivalents only. No automatic synonym expansion from punctuation.
MERGE = {("to find", "verb"): ["encontrar", "hallar"],
         ("previous", "adj"): ["anterior", "previo"],
         ("crime", "noun"): ["crimen", "delito"]}


def read_pool(root, name):
    path = root / (name + ".csv")
    if sha256(path.read_bytes()).hexdigest() != FILES[name]:
        raise ValueError("Unexpected B.3 file " + name)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def reconcile(rows, changes, old, rules, prior):
    identities, spellings, prompts = set(), set(), {}
    for row in rows:
        key, word, pos = row["key"], row["word"], row["pos"]
        previous = row["original_id"]
        original = old[previous] if previous else None
        cue = changes.get(key, row["cue"])
        hint = row["hint"]
        answers = MERGE.get((cue, pos), json.loads(row["answers"]))
        reason = policy(word, cue, hint, answers)
        if reason or key in RESTRICT_SENSE or cue == "-" or len(cue) > 24 or ";" in cue:
            raise ValueError((key, reason or cue))
        if word not in answers or any(x != y and y.startswith(x) for x in answers for y in answers):
            raise ValueError("Invalid answers " + key)
        if not original:
            status, ordinal = "addition", 1
        elif word != original["target_word"]:
            status, ordinal = "new lemma", 1
        elif key in NEW:
            status, ordinal = "new sense", 2
        else:
            status, ordinal = "reuse", 1
        uid = proposed_id(word, pos, ordinal)
        if (uid in identities or (word, pos) in spellings or uid in prior
                or (status == "reuse" and uid != previous)
                or (status != "reuse" and uid in old)):
            raise ValueError("Reserved or duplicate identity " + key)
        for check in (previous, uid):
            if rules.get(check, {}).get("Decision") in {"Exclude", "Investigate"}:
                raise ValueError("Held identity " + key)
        identities.add(uid)
        spellings.add((word, pos))
        prompt = (normalize("NFC", cue).casefold(), pos, hint.casefold())
        if prompts.setdefault(prompt, sorted(answers)) != sorted(answers):
            raise ValueError("Prompt collision " + str(prompt))
        yield dict(word=word, pos=pos, cue=cue, hint=hint, answers=sorted(answers),
                   proposed_id=uid, sense_tag=f"{pos}.{ordinal}", original_id=previous,
                   mapping=status, family=key, prior_cue=row["cue"], rank=int(row["rank"]),
                   old_cue=original["primary_english_gloss"] if original else "",
                   identical_spelling=cue.casefold() == word.casefold())


def build(base, decisions, pool, out):
    if sha256(decisions.read_bytes()).hexdigest() != CSV:
        raise ValueError("Use the December decision file")
    old, rules, prior = read_inputs(base, decisions, None)
    edits = json.loads(Path(__file__).with_name("es_pilot_cues.json").read_bytes())
    original = read_pool(pool, "candidate")
    extra = read_pool(pool, "comparison")
    if not edits.keys() <= {w["key"] for w in original}:
        raise ValueError("Stale edits")
    rows = [w for w in original if edits.get(w["key"]) != "-"]
    rows.extend(w for w in extra if w["word"] in FILL)
    result = list(reconcile(rows, edits, old, rules, prior))
    if len(result) != 2000 or not NEW <= {w["family"] for w in result}:
        raise ValueError("Check pool membership")
    mapped = {w["original_id"]: w for w in result if w["original_id"]}
    ledger = []
    for uid, item in old.items():
        proposal = mapped.get(uid, {})
        ledger.append(dict(original_id=uid, word=item["target_word"], pos=item["pos"],
                           disposition=proposal.get("mapping", "withheld"),
                           decision=rules.get(uid, {}).get("Decision", ""),
                           proposed_id=proposal.get("proposed_id", "")))
    out.mkdir(parents=True, exist_ok=False)
    write(out / "identity.json", dict(status="PROPOSED ONLY", rows=result, history=ledger))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "decisions", "pool", "out"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    build(args.base, args.decisions, args.pool, args.out)
