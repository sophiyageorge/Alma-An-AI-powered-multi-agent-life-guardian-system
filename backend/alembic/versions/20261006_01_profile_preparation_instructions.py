"""Add custom meal preparation instructions to user profiles.

Revision ID: 20261006_01
Revises: 20260916_01
Create Date: 2026-10-06
"""
from alembic import op
import sqlalchemy as sa


revision = "20261006_01"
down_revision = "20260916_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_profiles",
        sa.Column("preparation_instructions", sa.Text(), server_default="", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("user_profiles", "preparation_instructions")
