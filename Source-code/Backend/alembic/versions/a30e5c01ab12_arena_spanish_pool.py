"""Shared vocabulary and immutable Spanish competition snapshots."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "a30e5c01ab12"
down_revision = "683f7d00035f"
branch_labels = None
depends_on = None


def prompt_columns():
    return [
        sa.Column("target_word", sa.String(), nullable=False),
        sa.Column("pos", sa.String(16), nullable=False),
        sa.Column("primary_english_gloss", sa.String(), nullable=False),
        sa.Column("context_hint", sa.String(24)),
        sa.Column("accepted_answers", JSONB(), nullable=False),
        sa.Column("effort_units", sa.Integer(), nullable=False),
    ]


def upgrade():
    op.create_table(
        "vocabulary",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("language_code", sa.String(16), nullable=False),
        sa.Column("reading", sa.String()),
        sa.Column("sense_tag", sa.String(), nullable=False),
        *prompt_columns(),
        sa.Column("grapheme_count", sa.Integer(), nullable=False),
        sa.Column("frequency_rank", sa.Integer(), nullable=False),
        sa.Column("source", JSONB(), nullable=False),
        sa.UniqueConstraint("language_code", "target_word", "reading", "sense_tag",
                            name="uq_vocabulary_identity", postgresql_nulls_not_distinct=True),
    )
    op.create_table(
        "arena_pool",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("language_code", sa.String(16), nullable=False),
        sa.Column("pool_version", sa.Integer(), nullable=False),
        sa.Column("bin_edges", JSONB(), nullable=False),
        sa.Column("manifest", JSONB(), nullable=False),
        sa.UniqueConstraint("language_code", "pool_version", name="uq_arena_version"),
    )
    op.create_table(
        "arena_pool_member",
        sa.Column("pool_id", sa.Integer(), sa.ForeignKey("arena_pool.id"), primary_key=True),
        sa.Column("word_id", sa.Uuid(), sa.ForeignKey("vocabulary.id"), primary_key=True),
        sa.Column("effort_bin", sa.Integer(), nullable=False),
        *prompt_columns(),
    )


def downgrade():
    op.drop_table("arena_pool_member")
    op.drop_table("arena_pool")
    op.drop_table("vocabulary")
