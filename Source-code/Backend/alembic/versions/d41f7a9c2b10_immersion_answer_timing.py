"""TA-3: answer timing and retry id on review_logs

Revision ID: d41f7a9c2b10
Revises: cb72fca998fe
"""
from alembic import op
import sqlalchemy as sa

revision = "d41f7a9c2b10"
down_revision = "cb72fca998fe"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("review_logs", sa.Column("answer_id", sa.Uuid(), nullable=True))
    op.add_column("review_logs", sa.Column("response_ms", sa.Integer(), nullable=True))
    op.add_column("review_logs", sa.Column(
        "fast", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_unique_constraint("uq_review_logs_answer_id", "review_logs", ["answer_id"])


def downgrade() -> None:
    op.drop_constraint("uq_review_logs_answer_id", "review_logs", type_="unique")
    for column in ("fast", "response_ms", "answer_id"):
        op.drop_column("review_logs", column)
