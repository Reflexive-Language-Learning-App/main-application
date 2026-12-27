"""Public-source phase only. Build a deterministic local Spanish evidence index."""
import argparse
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import re
from unicodedata import normalize

WORD = re.compile("[a-záéíóúñü]+")
POS = {"noun", "verb", "adj", "adv"}


def collect(source):
    from wordfreq import iter_wordlist, word_frequency

    if version("wordfreq") != "3.1.1":
        raise ValueError("Install the pinned seed extra")
    freq = {s: round(word_frequency(s, "es", wordlist="large") * 10**12)
            for s in iter_wordlist("es", wordlist="large") if WORD.fullmatch(s)}
    links = defaultdict(set)
    heads = defaultdict(list)
    h = sha256()
    with source.open("rb") as stream:
        for line_no, line in enumerate(stream, 1):
            h.update(line)
            if not line.strip():
                continue
            entry = json.loads(line)
            surface = normalize("NFC", entry["word"])
            if entry.get("lang_code") != "es" or not WORD.fullmatch(surface.casefold()):
                continue
            pos = entry["pos"]
            form = surface.casefold()
            if pos not in POS or form != surface:
                links[form].add("#other")
                continue
            key = surface + "|" + pos
            for i, sense in enumerate(entry.get("senses", [])):
                refs = sense.get("form_of") or entry.get("form_of")
                if refs:
                    for ref in refs:
                        lemma = ref["word"] if isinstance(ref, dict) else ref
                        links[form].add(normalize("NFC", lemma) + "|" + pos)
                    continue
                tags = sorted(set(entry.get("tags", [])) | set(sense.get("tags", [])))
                if not sense.get("glosses") or {"form-of", "alt-of", "misspelling"} & set(tags):
                    continue
                links[form].add(key)
                heads[key].append(dict(ref=[line_no, i], tags=tags,
                                       glosses=sense["glosses"], topics=sense.get("topics", []),
                                       labels=sense.get("raw_tags", []),
                                       examples=len(sense.get("examples", [])),
                                       raw=sense.get("raw_glosses", [])))
    # Preserve contested mass separately. Excluding a competitor later must
    # never turn its ambiguous tokens into the remaining head's evidence.
    ledger = defaultdict(list)
    for form, candidates in sorted(links.items()):
        if form not in freq:
            continue
        for key in sorted(candidates):
            if key in heads:
                ledger[key].append([form, freq[form], len(candidates)])
    return dict(kaikki=h.hexdigest(), wordfreq=version("wordfreq"), scale=10**12,
                heads=heads, forms=ledger)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Use a fresh index path")
    data = collect(args.source)
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    print(len(data["heads"]), "heads", data["kaikki"])


if __name__ == "__main__":
    main()
