"""TA-3: turns a typed answer and its timing into an FSRS rating (pure).

`response_ms` is prompt shown -> first keystroke. The settings are starting
values, to be tuned from `review_logs` once real learners have used them.
"""

from collections.abc import Sequence
from statistics import median

from app.modules.immersion.scheduling.review import Rating

FAST_MS = 1500
HARD_MULTIPLIER = 1.5
MEDIAN_MIN_SAMPLES = 15
MEDIAN_WINDOW = 50
EASY_RUN = 3


def is_fast(*, correct: bool, response_ms: int | None, backspaced: bool, studied: bool) -> bool:
    """A word studied just before typing is short-term memory, never "fast"."""
    return (correct and not backspaced and not studied
            and response_ms is not None and response_ms <= FAST_MS)


def rate(*, correct: bool, fast: bool, response_ms: int | None,
         previous_fast: Sequence[bool], recent_ms: Sequence[int]) -> Rating:
    """`previous_fast` is newest first; `recent_ms` holds past correct answers."""
    if not correct:
        return Rating.AGAIN
    if fast:
        needed = EASY_RUN - 1
        run = len(previous_fast) >= needed and all(previous_fast[:needed])
        return Rating.EASY if run else Rating.GOOD
    if (response_ms is not None and response_ms > FAST_MS
            and len(recent_ms) >= MEDIAN_MIN_SAMPLES
            and response_ms > HARD_MULTIPLIER * median(recent_ms[:MEDIAN_WINDOW])):
        return Rating.HARD
    return Rating.GOOD
