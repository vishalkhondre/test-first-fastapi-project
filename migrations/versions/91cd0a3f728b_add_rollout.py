"""Keep existing flags at full rollout."""

from alembic import op
import sqlalchemy as sa

revision = "91cd0a3f728b"
down_revision = "7d3b21f6c9a4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "flags",
        sa.Column("rollout", sa.Integer(), nullable=False, server_default="100"),
    )
    op.create_check_constraint("ck_flags_rollout", "flags", "rollout BETWEEN 0 AND 100")


def downgrade() -> None:
    op.drop_constraint("ck_flags_rollout", "flags", type_="check")
    op.drop_column("flags", "rollout")
