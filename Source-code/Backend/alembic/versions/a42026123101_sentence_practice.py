"""Spanish sentence preferences, current attempt and bounded exposure history."""
from alembic import op
import sqlalchemy as sa

revision = "a42026123101"
down_revision = "a35f20261228"


def upgrade():
    op.add_column("user_language_state", sa.Column("sentence_practice", sa.JSON()))


def downgrade():
    op.drop_column("user_language_state", "sentence_practice")
