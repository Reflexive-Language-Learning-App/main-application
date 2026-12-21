"""TA-1 §3.3 — the review function.

Wraps `py-fsrs` so no other code touches the library directly: callers
only ever see `CardState`/`ReviewLog`/`Rating`, not `fsrs.Card`.

Scheduler settings live in one place (the module constants below):
desired retention `0.9`, learning steps 1 min and 10 min, relearning
step 10 min. Fuzzing is on by default (production) and off in tests —
tests pass `enable_fuzzing=False` to get deterministic due times; this
is the one knob the wrapper exposes, nothing else about the library
leaks through it.

`now` is always passed in, never read from the clock, so every
scheduling decision stays reproducible in a test.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import IntEnum

import fsrs

# Single source of truth for scheduler behaviour (doc §3.3).
DESIRED_RETENTION = 0.9
LEARNING_STEPS: tuple[timedelta, ...] = (timedelta(minutes=1), timedelta(minutes=10))
RELEARNING_STEPS: tuple[timedelta, ...] = (timedelta(minutes=10),)


class Rating(IntEnum):
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4


@dataclass(frozen=True)
class CardState:
    """The library's own card fields, copied out so nothing downstream
    needs to import `fsrs`."""

    state: int  # 1 Learning, 2 Review, 3 Relearning (the library's values)
    step: int | None
    stability: float | None
    difficulty: float | None
    due: datetime  # timezone-aware, UTC
    last_review: datetime | None


@dataclass(frozen=True)
class ReviewLog:
    rating: Rating
    reviewed_at: datetime


def _scheduler(*, enable_fuzzing: bool) -> fsrs.Scheduler:
    """The internal scheduler factory — the one place a library object is
    constructed. `enable_fuzzing` is its only caller-visible knob."""
    return fsrs.Scheduler(
        desired_retention=DESIRED_RETENTION,
        learning_steps=LEARNING_STEPS,
        relearning_steps=RELEARNING_STEPS,
        enable_fuzzing=enable_fuzzing,
    )


def _to_library_card(card: CardState) -> fsrs.Card:
    return fsrs.Card(
        state=fsrs.State(card.state),
        step=card.step,
        stability=card.stability,
        difficulty=card.difficulty,
        due=card.due,
        last_review=card.last_review,
    )


def _from_library_card(card: fsrs.Card) -> CardState:
    return CardState(
        state=int(card.state),
        step=card.step,
        stability=card.stability,
        difficulty=card.difficulty,
        due=card.due,
        last_review=card.last_review,
    )


def new_card(now: datetime) -> CardState:
    """A brand-new, unreviewed card, due immediately at `now`."""
    return _from_library_card(fsrs.Card(due=now))


def review(
    card: CardState,
    rating: Rating,
    now: datetime,
    *,
    enable_fuzzing: bool = True,
) -> tuple[CardState, ReviewLog]:
    """Apply one review to `card` at time `now`, returning the new state
    and the log entry to persist (TA-2 appends it to `review_logs`)."""
    scheduler = _scheduler(enable_fuzzing=enable_fuzzing)
    new_library_card, _library_log = scheduler.review_card(
        _to_library_card(card), fsrs.Rating(int(rating)), now
    )
    return _from_library_card(new_library_card), ReviewLog(rating=rating, reviewed_at=now)
