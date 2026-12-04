"""ReflexArena module — sprint configuration, server-side scoring /
anti-cheat, arithmetic mode.

Server-side scoring contract and anti-cheat timing are still open
questions — see `Documentation/Proposal/pre_implementation_decisions.md`
§1–2 and `Documentation/Proposal/reflex_arena.md`. No slices implemented
yet; this is a routing stub only.
"""

from fastapi import APIRouter

router = APIRouter()
