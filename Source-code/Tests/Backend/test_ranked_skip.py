"""Scoring from frozen answer sets, independent of which synonym was issued."""
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.modules.reflex_arena.scoring import Event, grade, ranked_skip_cost


@pytest.mark.parametrize("canonical,answers", [
    (9, ["encontrar", "hallar"]),
    (6, ["hallar", "encontrar"]),
])
@pytest.mark.parametrize("typed,earned", [("hallar", 6), ("encontrar", 9)])
def test_ranked_and_unranked(canonical, answers, typed, earned):
    solved, skipped = uuid4(), uuid4()
    member = SimpleNamespace(effort_units=canonical, accepted_answers=answers)
    members = {solved: member, skipped: member}
    events = [
        Event(word_id=solved, typed_answer=typed, reaction_ms=1000, deleted_units=0, is_skipped=False),
        Event(word_id=skipped, typed_answer="e", reaction_ms=500, deleted_units=4, is_skipped=True),
    ]
    for ranked, cost in [(True, 3), (False, 0)]:
        result = grade(events, members, ranked, 60)
        assert result["solved_units"] == earned
        assert result["net_score"] == earned - cost
        assert result["skips"] == 1
        assert result["deleted_units"] == 0


def test_accent_effort_rounding_and_minimum():
    for answers, units, cost in [(["canción", "música"], 8, 4), (["ir"], 2, 2), (["hablar"], 6, 3)]:
        assert ranked_skip_cost(SimpleNamespace(accepted_answers=answers, effort_units=units)) == cost
