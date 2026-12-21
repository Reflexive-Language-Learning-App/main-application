"""Track A TA-1 — scheduling core (pure Python, no database).

See `Documentation/Implementation/Track A — Initial Implementation,
Core Loop.md` §3. Three pieces live here: the review wrapper around
`py-fsrs` (`review.py`), the session-queue builder (`queue.py`), and
the shared answer rule, which lives in `app.core.answer_rules` instead
because both Track A and Track B need it.

Nothing in this package touches a database, an endpoint, or a screen.
"""
