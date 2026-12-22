from sqlalchemy import DateTime, Float, Index, text, Column, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB

from app.core.db import Base
from app.modules.content.models import Vocabulary


class ArenaPool(Base):
    __tablename__ = "arena_pool"
    __table_args__ = (UniqueConstraint("language_code", "pool_version",
                                       name="uq_arena_version"),)
    id = Column(Integer, primary_key=True)
    language_code = Column(String(16), nullable=False)
    pool_version = Column(Integer, nullable=False)
    bin_edges = Column(JSONB, nullable=False)
    manifest = Column(JSONB, nullable=False)


class ArenaMember(Base):
    """Stage 4 must grade and display from this snapshot, even after vocabulary edits."""
    __tablename__ = "arena_pool_member"
    pool_id = Column(ForeignKey(ArenaPool.id), primary_key=True)
    word_id = Column(ForeignKey(Vocabulary.id), primary_key=True)
    effort_bin = Column(Integer, nullable=False)
    effort_units = Column(Integer, nullable=False)
    target_word = Column(String, nullable=False)
    accepted_answers = Column(JSONB, nullable=False)
    primary_english_gloss = Column(String, nullable=False)
    context_hint = Column(String(24))
    pos = Column(String(16), nullable=False)



class SprintContext:
    user_id = Column(Uuid, ForeignKey("user.id"), nullable=False)
    language_code = Column(String(16), nullable=False)
    mode = Column(String(20), nullable=False)
    pool_version = Column(Integer, nullable=False)
    duration_s = Column(Integer, nullable=False)


class SprintSession(SprintContext, Base):
    __tablename__ = "sprint_sessions"
    __table_args__ = (
        Index("uq_open_sprint", "user_id", unique=True,
              postgresql_where=text("status IN ('issued', 'begun')")),
    )
    session_id = Column(Uuid, primary_key=True)
    pool_id = Column(ForeignKey(ArenaPool.id), nullable=False)
    batches = Column(JSONB, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=False)
    begin_at = Column(DateTime(timezone=True))
    status = Column(String(16), nullable=False)


class SprintRun(SprintContext, Base):
    __tablename__ = "sprint_runs"
    __table_args__ = (
        Index("ix_sprint_history", "user_id", "created_at"),
        Index("ix_sprint_scores", "language_code", "mode", "duration_s", "net_score"),
    )
    session_id = Column(ForeignKey(SprintSession.session_id), primary_key=True)
    word_log = Column(JSONB, nullable=False)
    input_method = Column(String(24), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    net_score = Column(Integer, nullable=False)
    solved_units = Column(Integer, nullable=False)
    deleted_units = Column(Integer, nullable=False)
    words_solved = Column(Integer, nullable=False)
    skips = Column(Integer, nullable=False)
    mismatches = Column(Integer, nullable=False)
    accuracy = Column(Float, nullable=False)
    units_per_sec = Column(Float, nullable=False)
