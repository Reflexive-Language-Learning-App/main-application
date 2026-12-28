"""Keep the original review result for idempotent retries."""
from alembic import op
import sqlalchemy as sa

revision = "a35f20261228"
down_revision = "a35e20261228"


def upgrade():
    op.add_column("review_logs", sa.Column("receipt", sa.JSON(), nullable=True))


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT FROM review_logs WHERE receipt IS NOT NULL)")):
        raise RuntimeError("Review receipts exist. Restore a coordinated backup instead of dropping retry history.")
    op.drop_column("review_logs", "receipt")
