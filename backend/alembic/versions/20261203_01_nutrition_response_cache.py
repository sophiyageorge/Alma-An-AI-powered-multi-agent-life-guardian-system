"""Persist validated nutrition LLM responses for prompt reuse."""
from alembic import op
import sqlalchemy as sa


revision = "20261203_01"
down_revision = "20261006_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "nutrition_response_cache",
        sa.Column("prompt_hash", sa.String(length=64), primary_key=True),
        sa.Column("response_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("nutrition_response_cache")
