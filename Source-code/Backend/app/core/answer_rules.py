"""Shared answer-grading rule (Track A TA-1, proposal §10.4).

NFC + case-insensitive comparison; accents and ñ are strict, nothing is
trimmed or stripped. This is the same rule the Reflex Arena frontend
implements in `Source-code/Frontend/src/lib/arena/grading.ts` — this
module is the backend's one copy of it (per
`Documentation/Implementation/Track A — Initial Implementation, Core
Loop.md` §3.2 and `Documentation/Foundational/architecture.md`'s
non-domain-code convention), so that Track A and the Reflex Arena's
server (its Stage 4) never maintain two definitions that can drift
apart.

Deliberately uses `str.lower()`, not `str.casefold()`: casefold is more
aggressive about Unicode case folding than a browser's
`String.prototype.toLocaleLowerCase`, which is what the frontend rule
is built on, and the two must agree on every case.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence


def normalize_answer(text: str) -> str:
    """NFC-normalize, then lowercase. No trimming, no accent stripping."""
    return unicodedata.normalize("NFC", text).lower()


def is_correct(typed: str, accepted: Sequence[str]) -> bool:
    """True iff `normalize_answer(typed)` equals `normalize_answer(a)` for
    some `a` in `accepted`."""
    want = normalize_answer(typed)
    return any(normalize_answer(accepted_answer) == want for accepted_answer in accepted)
