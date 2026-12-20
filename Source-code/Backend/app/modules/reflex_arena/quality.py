"""Offline diagnostics. Ranking comparisons never affect membership."""
from collections import Counter

from .spanish import prompt_flags


def quality_report(words, audit, previous, unused, unresolved):
    before = {str(w["id"]): w for w in previous}
    prompts = Counter(w["primary_english_gloss"].casefold() for w in words)
    details, flagged, dominated, changes = [], [], [], []
    for w in words:
        uid = str(w["id"])
        word, pos = w["target_word"], w["pos"]
        gloss = w["primary_english_gloss"]
        parts = sorted(audit["contributions"][word, pos], key=lambda p: -p[1])
        total = sum(value for _, value in parts)
        surface, amount = parts[0]
        details.append(dict(id=uid, word=word, pos=pos, mass=total, forms=parts))
        if surface != word and amount >= 0.8 * total:
            dominated.append(dict(id=uid, word=word, dominant=surface, share=amount / total))
        reasons = prompt_flags(gloss)
        if gloss.casefold() == word:
            reasons.append("identical")
        if reasons:
            flagged.append(dict(id=uid, word=word, gloss=gloss, reasons=reasons))
        if previous:
            old = before.pop(uid, {})
            changes.append(dict(id=uid, word=word, pos=pos, old=old.get("frequency_rank"),
                                new=w["frequency_rank"],
                                gloss_changed=bool(old and old["primary_english_gloss"] != gloss)))
    return dict(distribution={str(k): dict(Counter(w["pos"] for w in words[:k]))
                              for k in (20, 50, 100, 500, 2000)},
                excluded_forms=sorted(audit["excluded_forms"], key=lambda r: -r["mass"]),
                contributions=details, dominant_inflections=dominated, flagged=flagged,
                duplicate_prompts={k: n for k, n in prompts.items() if n > 1},
                unresolved_count=len(unresolved), unused_correction_ids=unused,
                rank_changes=changes, removed_ids=sorted(before))
