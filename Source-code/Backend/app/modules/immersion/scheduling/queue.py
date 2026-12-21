"""TA-1 §3.4 — the session builder.

Given the learner's due words, slow-reflex words and fresh words,
assembles one session using the settled rule (`Documentation
/Implementation/Track A — Initial Implementation, Core Loop.md` §3.4,
referring to the algorithm approved in
`../Proposal/track-a-v1/track_a_v1.md` §4.1).

No database, no network: callers are expected to pass already-sorted
slices (due earliest-first, slow worst-first, fresh most-common-first)
— this module only applies the quota math and slices them.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class DueWord:
    word_id: UUID
    due: datetime


@dataclass(frozen=True)
class SlowWord:
    word_id: UUID
    severity: float  # higher = worse


@dataclass(frozen=True)
class FreshWord:
    word_id: UUID
    frequency_rank: int  # lower = more common


@dataclass(frozen=True)
class SessionPlan:
    due: list[UUID]
    slow: list[UUID]
    fresh: list[UUID]

    @property
    def ordered(self) -> list[UUID]:
        """due + slow + fresh, in that order."""
        return [*self.due, *self.slow, *self.fresh]


def _quotas(size: int, mix: tuple[float, float, float]) -> tuple[int, int, int]:
    """`size * mix`, rounded by largest remainder, ties going to due
    reviews (index 0 of `mix`). `size=20, mix=(0.4, 0.3, 0.3)` gives
    `(8, 6, 6)`."""
    ideal = [size * m for m in mix]
    base = [int(x) for x in ideal]  # floor; mix entries are non-negative
    remainder = size - sum(base)
    # Largest fractional part first; equal fractions favour the lower
    # index, and index 0 is due — so ties go to due, as specified.
    order = sorted(range(len(mix)), key=lambda i: (-(ideal[i] - base[i]), i))
    for i in order[:remainder]:
        base[i] += 1
    return base[0], base[1], base[2]


def assemble_queue(
    due: list[DueWord],
    slow: list[SlowWord],
    fresh: list[FreshWord],
    *,
    size: int = 20,
    fresh_cap: int = 8,
    mix: tuple[float, float, float] = (0.4, 0.3, 0.3),
) -> SessionPlan:
    """Assemble one session from the three slices.

    1. Take slow reviews up to their quota; any unused slow quota is
       freed to due reviews.
    2. Take due reviews up to their quota plus whatever slow freed.
    3. Fill with fresh words, capped by `fresh_cap` (not the fresh
       quota — `fresh_cap` is the hard ceiling on brand-new words per
       session regardless of how much room the mix would otherwise
       give fresh) and by whatever room remains.
    4. If slots still remain because fresh ran out, top up with more
       due words.
    """
    quota_due, quota_slow, _quota_fresh = _quotas(size, mix)

    slow_taken = min(len(slow), quota_slow)
    freed = quota_slow - slow_taken

    due_taken = min(len(due), quota_due + freed)

    fresh_taken = min(len(fresh), fresh_cap, size - due_taken - slow_taken)

    remaining = size - due_taken - slow_taken - fresh_taken
    if remaining > 0:
        due_taken += min(remaining, len(due) - due_taken)

    return SessionPlan(
        due=[w.word_id for w in due[:due_taken]],
        slow=[w.word_id for w in slow[:slow_taken]],
        fresh=[w.word_id for w in fresh[:fresh_taken]],
    )
