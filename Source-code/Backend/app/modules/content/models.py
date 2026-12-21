from sqlalchemy import Column, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB

from app.core.db import Base


class Vocabulary(Base):
    __tablename__ = "vocabulary"
    __table_args__ = (
        UniqueConstraint("language_code", "target_word", "reading", "sense_tag",
                         name="uq_vocabulary_identity", postgresql_nulls_not_distinct=True),
    )

    id = Column(Uuid, primary_key=True)
    language_code = Column(String(16), nullable=False)
    target_word = Column(String, nullable=False)
    reading = Column(String)
    sense_tag = Column(String, nullable=False)
    pos = Column(String(16), nullable=False)
    primary_english_gloss = Column(String, nullable=False)
    context_hint = Column(String(24))
    accepted_answers = Column(JSONB, nullable=False)
    grapheme_count = Column(Integer, nullable=False)
    effort_units = Column(Integer, nullable=False)
    frequency_rank = Column(Integer, nullable=False)
    source = Column(JSONB, nullable=False)
