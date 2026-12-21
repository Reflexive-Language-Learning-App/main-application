"""Track A TA-2: per-learner progress, review log, language state.

See `Documentation/Implementation/Track A — Initial Implementation,
Core Loop.md` §4. Builds on Arena Stage 3's shared `vocabulary` table
(revision `a30e5c01ab12`) and `user` (Identity & Auth Stage 1).
"""
from alembic import op
import sqlalchemy as sa

revision = "cb72fca998fe"
down_revision = "a30e5c01ab12"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "user_word_progress",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("user.id"), nullable=False),
        sa.Column("word_id", sa.Uuid(), sa.ForeignKey("vocabulary.id"), nullable=False),
        sa.Column("state", sa.SmallInteger(), nullable=False),
        sa.Column("step", sa.SmallInteger()),
        sa.Column("stability", sa.Float()),
        sa.Column("difficulty", sa.Float()),
        sa.Column("due", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_review", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                   server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                   server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "word_id", name="uq_user_word_progress_user_word"),
    )
    op.create_index(
        "ix_user_word_progress_user_due", "user_word_progress", ["user_id", "due"]
    )

    op.create_table(
        "review_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("user.id"), nullable=False),
        sa.Column("word_id", sa.Uuid(), sa.ForeignKey("vocabulary.id"), nullable=False),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_review_logs_user_reviewed", "review_logs", ["user_id", "reviewed_at"]
    )

    op.create_table(
        "user_language_state",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("user.id"), primary_key=True),
        sa.Column("language_code", sa.String(16), primary_key=True),
        sa.Column("placement_rank", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("focus_track", sa.String()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                   server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                   server_default=sa.func.now()),
    )


def downgrade():
    op.drop_table("user_language_state")
    op.drop_index("ix_review_logs_user_reviewed", table_name="review_logs")
    op.drop_table("review_logs")
    op.drop_index("ix_user_word_progress_user_due", table_name="user_word_progress")
    op.drop_table("user_word_progress")
