"""TA-2 §4.2 — `user_word_progress`, `review_logs`, `user_language_state`.

Plain SQLAlchemy 2.0 Declarative `Column` style, matching
`app.modules.content.models` and `app.modules.reflex_arena.models` —
the other two domain modules that share `vocabulary.id` — rather than
`identity.models`'s `Mapped`/`mapped_column` style, which exists there
only because it's tied to `fastapi-users`' own base classes.

Both `user_id` and `word_id` foreign keys are deliberately plain, with
no `ondelete=CASCADE` (doc §4.2: "no cascade").
"""

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    false,
    func,
)

from app.core.db import Base


class UserWordProgress(Base):
    """One row per learner and word: the FSRS state and when it is next
    due. Upserted (never duplicated) by `queries.save_review`."""

    __tablename__ = "user_word_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "word_id", name="uq_user_word_progress_user_word"),
        Index("ix_user_word_progress_user_due", "user_id", "due"),
    )

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("user.id"), nullable=False)
    word_id = Column(Uuid, ForeignKey("vocabulary.id"), nullable=False)
    state = Column(SmallInteger, nullable=False)  # the library's state value
    step = Column(SmallInteger)
    stability = Column(Float)
    difficulty = Column(Float)
    due = Column(DateTime(timezone=True), nullable=False)
    last_review = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class ReviewLogEntry(Base):
    """Append-only history of every review — doc §4.2: "it cannot be
    recreated later." Nothing updates or deletes a row."""

    __tablename__ = "review_logs"
    __table_args__ = (Index("ix_review_logs_user_reviewed", "user_id", "reviewed_at"),
                      UniqueConstraint("answer_id", name="uq_review_logs_answer_id"))

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(Uuid, ForeignKey("user.id"), nullable=False)
    word_id = Column(Uuid, ForeignKey("vocabulary.id"), nullable=False)
    rating = Column(SmallInteger, nullable=False)  # 1-4
    reviewed_at = Column(DateTime(timezone=True), nullable=False)
    # TA-3: retry guard, first-keystroke time and the Easy-run flag.
    answer_id = Column(Uuid)
    receipt = Column(JSON)
    response_ms = Column(Integer)
    fast = Column(Boolean, nullable=False, server_default=false())


class UserLanguageState(Base):
    """Per learner and language: the starting frequency rank (set by
    placement in TA-5) and the chosen Focus Track."""

    __tablename__ = "user_language_state"

    user_id = Column(Uuid, ForeignKey("user.id"), primary_key=True)
    language_code = Column(String(16), primary_key=True)
    placement_rank = Column(Integer, nullable=False, server_default="1")  # the start
    # One of core_survival, fluency_news, culture_media, mastery_native,
    # set in TA-5. Not yet a DB-level CHECK: that set belongs to TA-5's
    # code, not to this table (no other table in this codebase
    # CHECK-constrains a small fixed-value string column either, e.g.
    # `vocabulary.pos`).
    focus_track = Column(String)
    sentence_practice = Column(JSON)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class LessonProgress(Base):
    """One resumable cursor per learner and stable topic."""
    __tablename__ = "lesson_progress"

    user_id = Column(Uuid, ForeignKey("user.id"), primary_key=True)
    topic = Column(String(96), primary_key=True)
    state = Column(JSON, nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False,
                        server_default=func.now(), onupdate=func.now())
