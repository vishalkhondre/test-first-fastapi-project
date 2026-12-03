"""Add an optional target group to each flag."""

from alembic import op
import sqlalchemy as sa

revision = "7d3b21f6c9a4"
down_revision = "cf5c84ed4d84"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("flags", sa.Column("target_group", sa.String(64), nullable=True))


def downgrade() -> None:
    op.drop_column("flags", "target_group")
