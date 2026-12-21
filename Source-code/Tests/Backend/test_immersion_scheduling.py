"""Track A TA-1 — scheduling core (`app.modules.immersion.scheduling`).

Falsifiable question (Implementation doc §2, TA-1 row): for a fixed set
of cards and a fixed clock, does the session builder return exactly the
expected word IDs in the expected order for every mix and empty-slice
case, and does a review move `due` exactly as the library says?

No database: pure-Python tests, same as `test_answer_rules.py`.
"""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import fsrs
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Backend"))

from app.modules.immersion.scheduling.queue import (  # noqa: E402
    DueWord,
    FreshWord,
    SessionPlan,
    SlowWord,
    assemble_queue,
)
from app.modules.immersion.scheduling.review import (  # noqa: E402
    CardState,
    Rating,
    new_card,
    review,
)

NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# review.py
# ---------------------------------------------------------------------------


def _library_review(card: fsrs.Card, rating: fsrs.Rating, now: datetime) -> fsrs.Card:
    scheduler = fsrs.Scheduler(
        desired_retention=0.9,
        learning_steps=(timedelta(minutes=1), timedelta(minutes=10)),
        relearning_steps=(timedelta(minutes=10),),
        enable_fuzzing=False,
    )
    new_card_, _log = scheduler.review_card(card, rating, now)
    return new_card_


@pytest.mark.parametrize(
    "rating,wrapper_rating",
    [
        (fsrs.Rating.Again, Rating.AGAIN),
        (fsrs.Rating.Hard, Rating.HARD),
        (fsrs.Rating.Good, Rating.GOOD),
        (fsrs.Rating.Easy, Rating.EASY),
    ],
)
def test_review_wrapper_matches_a_direct_library_call(rating, wrapper_rating) -> None:
    """Proves the wrapper adds nothing wrong: same inputs, same outputs,
    as a direct call to `py-fsrs`."""
    wrapped_new, _wrapped_log = review(new_card(NOW), wrapper_rating, NOW, enable_fuzzing=False)

    library_new = _library_review(fsrs.Card(due=NOW), rating, NOW)

    assert wrapped_new.state == int(library_new.state)
    assert wrapped_new.step == library_new.step
    assert wrapped_new.stability == library_new.stability
    assert wrapped_new.difficulty == library_new.difficulty
    assert wrapped_new.due == library_new.due
    assert wrapped_new.last_review == library_new.last_review


@pytest.mark.parametrize(
    "rating,expected_delta,expected_state",
    [
        (Rating.AGAIN, timedelta(minutes=1), 1),  # Learning
        (Rating.HARD, timedelta(minutes=5, seconds=30), 1),  # Learning
        (Rating.GOOD, timedelta(minutes=10), 1),  # Learning
    ],
)
def test_review_pins_minute_scale_values_exactly(rating, expected_delta, expected_state) -> None:
    """Minute-scale results are pinned exactly — a tripwire for library
    upgrades (doc §3.3)."""
    new_state, log = review(new_card(NOW), rating, NOW, enable_fuzzing=False)
    assert new_state.due - NOW == expected_delta
    assert new_state.state == expected_state
    assert log.rating == rating
    assert log.reviewed_at == NOW


def test_review_pins_day_scale_value_within_one_day() -> None:
    """Easy on a brand-new card moves it to Review with a multi-day
    interval. Pinned to the actual observed value for the pinned
    library version (8 days with fsrs 6.3.4 and library-default
    parameters), within +/-1 day, per doc §3.3."""
    new_state, _log = review(new_card(NOW), Rating.EASY, NOW, enable_fuzzing=False)
    assert new_state.state == 2  # Review
    delta_days = (new_state.due - NOW).total_seconds() / 86400
    assert 7 <= delta_days <= 9


def test_a_second_good_at_due_time_moves_the_card_to_review_about_two_days() -> None:
    first_state, _ = review(new_card(NOW), Rating.GOOD, NOW, enable_fuzzing=False)
    assert first_state.due - NOW == timedelta(minutes=10)
    assert first_state.state == 1  # still Learning

    second_now = first_state.due
    second_state, _ = review(first_state, Rating.GOOD, second_now, enable_fuzzing=False)
    assert second_state.state == 2  # Review
    delta_days = (second_state.due - second_now).total_seconds() / 86400
    assert 1 <= delta_days <= 3


def test_new_card_is_due_immediately_and_unreviewed() -> None:
    card = new_card(NOW)
    assert card.due == NOW
    assert card.last_review is None
    assert card.state == 1  # Learning


def test_review_never_reads_the_wall_clock() -> None:
    """`now` is always passed in; the same inputs at two different `now`
    values must only differ by the time argument, never by some hidden
    `datetime.now()` call."""
    later = NOW + timedelta(days=365)
    state_a, log_a = review(new_card(NOW), Rating.GOOD, NOW, enable_fuzzing=False)
    state_b, log_b = review(new_card(later), Rating.GOOD, later, enable_fuzzing=False)
    assert state_b.due - later == state_a.due - NOW
    assert log_b.reviewed_at - later == log_a.reviewed_at - NOW


def test_card_state_round_trips_through_review_without_leaking_the_library() -> None:
    """`CardState` fields survive a round trip through `review`, and
    nothing outside this module ever needs to import `fsrs` directly."""
    state, _log = review(new_card(NOW), Rating.GOOD, NOW, enable_fuzzing=False)
    assert isinstance(state, CardState)
    again_state, _log2 = review(state, Rating.AGAIN, state.due, enable_fuzzing=False)
    assert isinstance(again_state, CardState)
    assert again_state.due > state.due


# ---------------------------------------------------------------------------
# queue.py
# ---------------------------------------------------------------------------


def _due(n: int) -> list[DueWord]:
    return [DueWord(word_id=uuid4(), due=NOW - timedelta(minutes=i)) for i in range(n)]


def _slow(n: int) -> list[SlowWord]:
    return [SlowWord(word_id=uuid4(), severity=float(n - i)) for i in range(n)]


def _fresh(n: int) -> list[FreshWord]:
    return [FreshWord(word_id=uuid4(), frequency_rank=i) for i in range(n)]


@pytest.mark.parametrize(
    "due_n,slow_n,fresh_n,expected_due,expected_slow,expected_fresh",
    [
        (20, 0, 20, 14, 0, 6),
        (14, 0, 20, 14, 0, 6),
        (10, 0, 20, 10, 0, 8),
        (5, 0, 20, 5, 0, 8),
        (0, 0, 30, 0, 0, 8),
        (0, 0, 3, 0, 0, 3),
        (30, 0, 0, 20, 0, 0),
        (0, 0, 0, 0, 0, 0),
    ],
)
def test_assemble_queue_doc_table(
    due_n, slow_n, fresh_n, expected_due, expected_slow, expected_fresh
) -> None:
    plan = assemble_queue(_due(due_n), _slow(slow_n), _fresh(fresh_n))
    assert len(plan.due) == expected_due
    assert len(plan.slow) == expected_slow
    assert len(plan.fresh) == expected_fresh
    assert len(plan.ordered) == expected_due + expected_slow + expected_fresh


@pytest.mark.parametrize(
    "due_n,slow_n,fresh_n,expected_due,expected_slow,expected_fresh",
    [
        (20, 6, 20, 8, 6, 6),
        (20, 2, 20, 12, 2, 6),
    ],
)
def test_assemble_queue_sanity_cases_with_slow_slice(
    due_n, slow_n, fresh_n, expected_due, expected_slow, expected_fresh
) -> None:
    plan = assemble_queue(_due(due_n), _slow(slow_n), _fresh(fresh_n))
    assert len(plan.due) == expected_due
    assert len(plan.slow) == expected_slow
    assert len(plan.fresh) == expected_fresh


def test_assemble_queue_quota_rounding_is_8_6_6_for_default_size_and_mix() -> None:
    # With plenty of every slice available, the default 20/0.4/0.3/0.3
    # quotas round to exactly 8 due / 6 slow / 6 fresh (no remainder).
    plan = assemble_queue(_due(20), _slow(20), _fresh(20))
    assert len(plan.due) == 8
    assert len(plan.slow) == 6
    assert len(plan.fresh) == 6


def test_assemble_queue_quota_rounding_ties_go_to_due() -> None:
    # size=7, mix=(0.4, 0.3, 0.3): ideal = 2.8 / 2.1 / 2.1 -> floor 2/2/2,
    # one slot left over goes to the largest fractional remainder (due's
    # 0.8), independent of the tie between slow and fresh's 0.1 each.
    plan = assemble_queue(_due(20), _slow(20), _fresh(20), size=7)
    assert len(plan.due) == 3
    assert len(plan.slow) == 2
    assert len(plan.fresh) == 2


def test_assemble_queue_ordered_is_due_then_slow_then_fresh_with_no_duplicates() -> None:
    due, slow, fresh = _due(20), _slow(6), _fresh(20)
    plan = assemble_queue(due, slow, fresh)
    ordered = plan.ordered
    assert ordered == [*plan.due, *plan.slow, *plan.fresh]
    assert len(ordered) == len(set(ordered))  # no duplicates
    # Due words are strictly the earliest-due prefix, in order.
    assert ordered[: len(plan.due)] == [w.word_id for w in due[: len(plan.due)]]


def test_assemble_queue_returns_a_session_plan_with_uuids() -> None:
    plan = assemble_queue(_due(5), _slow(0), _fresh(5))
    assert isinstance(plan, SessionPlan)
    assert all(isinstance(word_id, UUID) for word_id in plan.ordered)


def test_assemble_queue_empty_everything_is_an_empty_plan() -> None:
    plan = assemble_queue([], [], [])
    assert plan.ordered == []
