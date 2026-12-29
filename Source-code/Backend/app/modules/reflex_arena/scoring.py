"""Stage 4 wire events and independent scoring of a validated prefix."""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt

from app.core.answer_rules import is_correct
from .batches import effort_units


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")
    word_id: UUID
    typed_answer: str = Field(max_length=2048, pattern=r"^[^\x00]*$")
    reaction_ms: StrictInt = Field(ge=0, le=60500)
    deleted_units: StrictInt = Field(ge=0, le=1000000)
    is_skipped: StrictBool


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    input_method: Literal["physical_mapped"]
    words: list[Event] = Field(max_length=300)


def ranked_skip_cost(member):
    """Use the least typing effort in the frozen prompt's accepted answers."""
    units = min((effort_units(a) for a in member.accepted_answers if a),
                default=member.effort_units)
    return max(2, (units + 1) // 2)


def grade(events, members, ranked, seconds):
    solved = deleted = skips = penalty = count = mismatches = 0
    log = []
    for event in events:
        member = members[event.word_id]
        if event.is_skipped:
            skips += 1
            outcome = "skipped"
            if ranked:
                penalty += ranked_skip_cost(member)
        elif is_correct(event.typed_answer, member.accepted_answers):
            count += 1
            outcome = "solved"
            solved += effort_units(event.typed_answer)
            deleted += event.deleted_units
        else:
            outcome = "mismatch"
            mismatches += 1
        log.append(dict(event.model_dump(mode="json"), outcome=outcome))
    # Exact integer half-up, without rounding accuracy first.
    den = solved + deleted
    net = (2 * solved * solved + den) // (2 * den) if den else 0
    return dict(net_score=max(0, net - penalty), solved_units=solved,
                deleted_units=deleted, accuracy=solved / den if den else 1,
                skips=skips, words_solved=count, mismatches=mismatches,
                units_per_sec=solved / seconds, word_log=log)
