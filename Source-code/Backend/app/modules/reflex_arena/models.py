from sqlalchemy import Column, ForeignKey, Integer, String, UniqueConstraint, Uuid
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
