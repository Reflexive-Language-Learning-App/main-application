"""Resumable topic lessons."""

from alembic import op
import sqlalchemy as sa

revision = "a35e20261228"
down_revision = "7e19b27dc401"


def upgrade():
    op.create_table(
        "lesson_progress",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("user.id"), primary_key=True),
        sa.Column("topic", sa.String(96), primary_key=True),
        sa.Column("state", sa.JSON(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT FROM lesson_progress) OR EXISTS(SELECT FROM vocabulary WHERE source ? 'ta35')")):
        raise RuntimeError("Lesson or pilot data exists. Restore a coordinated backup instead.")
    op.drop_table("lesson_progress")
