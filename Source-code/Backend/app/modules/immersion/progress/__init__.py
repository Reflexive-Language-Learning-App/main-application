"""Track A TA-2 — per-learner state (the database).

See `Documentation/Implementation/Track A — Initial Implementation,
Core Loop.md` §4. TA-1 (`app.modules.immersion.scheduling`) is a pure
calculator; this package gives it a memory: three tables
(`user_word_progress`, `review_logs`, `user_language_state`) and the
public query functions around them. No other module touches these
tables directly — everything goes through `queries.py`.
"""
