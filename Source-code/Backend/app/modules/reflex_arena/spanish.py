"""Stream English Wiktionary's Spanish JSONL. No network, DB or NLP at import."""
from collections import Counter, defaultdict
import re
from unicodedata import normalize

from app.modules.content import make_word_id
from .batches import effort_units

WORD = re.compile("[a-záéíóúüñ]+")
POS = {"noun", "verb", "adj", "adv"}
LABELS = {"gastronomy": "food", "cooking": "food", "financial institution": "finance",
          "banking": "finance", "of a flavor": "taste", "flavor": "taste",
          "botany": "plants", "zoology": "animals", "medicine": "health"}
BAD_TAGS = {"obsolete", "archaic", "proper-noun", "abbreviation", "misspelling"}
FUNCTION = set("de la que el en y a los del se las por un para con no una al lo como "
               "su es le ya o este sí porque esta entre cuando muy sin sobre también "
               "me hasta hay donde quien desde todo nos durante todos uno les ni contra "
               "otros ese eso ante ellos e esto mí él tú yo te si mi pero más menos "
               "qué cuál cuándo cómo dónde quién cuya cuyo sus tu tus mis tan cada".split())


def clean(value):
    return normalize("NFC", value.strip())


def links(block):
    for ref in block.get("form_of", []):
        value = ref.get("word", "") if isinstance(ref, dict) else ref
        if isinstance(value, str):
            yield clean(value)


FUNCTION_POS = {"article", "det", "pron", "conj", "prep", "postp", "particle",
                "num", "number", "preposition", "conjunction", "pronoun", "determiner"}
REFERENCE = re.compile(
    r"\b(?:form|spelling|variant|inflection|conjugation|plural|abbreviation|diminutive|"
    r"participle|apocope|misspelling|equivalent|shortening|clipping|alternative) of\b"
    r"|^(?:see also|see |used (?:as|to)|literally |synonym of)", re.I)


def prompt_flags(gloss):
    reasons = []
    if len(gloss) > 40 or len(gloss.split()) > 6:
        reasons.append("length")
    if REFERENCE.search(gloss) or re.search(
            r"translated as|indicative|subjunctive|reflexive|third.person|grammatical|"
            r"past tense|(?:first|second|third) person|\[|\]", gloss, re.I):
        reasons.append("dictionary")
    return reasons


def primary(sense):
    """Return one display gloss and candidate domain labels from a lexical sense."""
    tags = set(sense.get("tags", []))
    if tags & (BAD_TAGS | {"form-of", "alt-of", "no-gloss"}) or sense.get("alt_of"):
        return None
    for raw in sense.get("glosses", []):
        gloss = " ".join(re.sub(r"\([^()]*\)", "", raw).strip(" .").split())
        if not gloss or REFERENCE.search(gloss) or re.match(r"^(?:plural|inflection|alternative form|conjugation) of ", gloss, re.I):
            continue
        labels = [*sense.get("topics", []), *re.findall(r"\(([^()]*)\)", raw),
                  *(t for t in sorted(tags) if t in LABELS)]
        for label in labels:
            hint = LABELS.get(label.lower(), label.lower()).strip()
            if hint and len(hint) <= 20 and len(hint.split()) <= 2:
                return gloss, hint
        return gloss, None
    return None


def rank(entries, frequencies, *, audit=None):
    """Resolve forms only to attested dictionary heads. Equal shares use linear mass."""
    heads, targets, stats = {}, defaultdict(set), Counter()
    function_forms = set()
    for entry in entries:
        word, pos = clean(entry.get("word", "")), entry.get("pos")
        if entry.get("lang_code", "es") != "es":
            continue
        if pos in FUNCTION_POS:
            function_forms.add(word)
            continue
        if (pos not in POS
                or not WORD.fullmatch(word)
                or BAD_TAGS.intersection(entry.get("tags", []))):
            continue
        refs = set(links(entry))
        senses = entry.get("senses", [])
        for sense in senses:
            refs.update(links(sense))
        # Some form entries have no useful sense, just a top-level link.
        if word in frequencies:
            targets[word].update((lemma, pos) for lemma in refs)
        if word in FUNCTION or entry.get("form_of") or "form-of" in entry.get("tags", []):
            continue
        if pos == "verb" and not word.endswith(("ar", "er", "ir", "ír", "arse", "erse", "irse", "írse")):
            continue
        key = (word, pos)
        fallback = None
        for sense in senses:
            if sense.get("form_of"):
                continue
            definition = primary(sense)
            if definition:
                fallback = fallback or definition
                if not prompt_flags(definition[0]):
                    fallback = definition
                    break
        if fallback:
            if key not in heads or (prompt_flags(heads[key][0]) and not prompt_flags(fallback[0])):
                heads[key] = fallback
            if word in frequencies:
                targets[word].add(key)

    if audit is not None:
        audit.update(excluded_forms=[], contributions=defaultdict(list))
    scores = Counter()
    for surface, mass in sorted(frequencies.items()):
        candidates = sorted(key for key in targets.get(surface, ()) if key in heads)
        if not candidates:
            stats["unmapped_or_filtered"] += 1
            continue
        # Do not discard an inflection merely because it appears in the
        # stop list (e.g. es -> ser). Require competing grammatical evidence.
        if surface in function_forms:
            stats["function_ambiguous"] += 1
            if audit is not None:
                audit["excluded_forms"].append(dict(surface=surface, mass=mass,
                                                    candidates=candidates))
            continue
        if len(candidates) > 1:
            stats["ambiguous"] += 1
        for key in candidates:
            share = mass / len(candidates)
            scores[key] += share
            if audit is not None:
                audit["contributions"][key].append((surface, share))
    ordered = sorted(scores, key=lambda k: (-scores[k], k))
    return [(key, heads[key], scores[key]) for key in ordered], dict(stats)


def prepare(ranked, corrections, limit=2000, *, unused=None):
    """Manual overrides keyed by stable ID. Reject stale or malformed overrides."""
    words, hints, prompts = [], {}, defaultdict(list)
    pending = set(corrections)
    for (word, pos), (gloss, label), _ in ranked:
        tag = pos + ".1"
        uid = make_word_id("es", word, None, tag)
        key = str(uid)
        fix = corrections.get(key, {})
        pending.discard(key)
        if not isinstance(fix, dict) or set(fix) - {"exclude", "hint", "answers", "gloss"}:
            raise ValueError(f"invalid correction for {key}")
        if fix.get("exclude") is True:
            continue
        gloss = clean(fix.get("gloss", gloss))
        answers = fix.get("answers", [])
        if not gloss or not isinstance(answers, list) or not all(WORD.fullmatch(a) for a in answers):
            raise ValueError(f"invalid gloss or accepted answers for {key}")
        row = dict(id=uid, target_word=word, language_code="es", reading=None,
                   sense_tag=tag, pos=pos, primary_english_gloss=gloss,
                   accepted_answers=sorted({word, *answers}), context_hint=None,
                   grapheme_count=len(word), effort_units=effort_units(word),
                   frequency_rank=len(words) + 1)
        words.append(row)
        prompts[gloss.casefold()].append(row)
        hints[uid] = label
        if len(words) == limit:
            break
    if unused is not None:
        unused.extend(sorted(pending))
    if (pending and unused is None) or len(words) != limit:
        raise ValueError(f"unused corrections: {sorted(pending)}; found {len(words)}/{limit} words")
    unresolved = []
    for group in prompts.values():
        collisions = defaultdict(list)
        for row in group:
            uid = row["id"]
            default = hints[uid] if len(group) > 1 else None
            hint = corrections.get(str(uid), {}).get("hint", default)
            if hint is not None:
                hint = " ".join(clean(hint).split())
                if not hint or len(hint) > 20 or len(hint.split()) > 2:
                    raise ValueError(f"invalid hint for {uid}")
            row["context_hint"] = hint
            collisions[row["pos"], (hint or "").casefold()].append(row)
        for same in collisions.values():
            if len(same) > 1 and len({tuple(r["accepted_answers"]) for r in same}) > 1:
                unresolved.extend(same)
    return words, unresolved
