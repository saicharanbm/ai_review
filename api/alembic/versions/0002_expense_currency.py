"""expense currency, store amounts in minor units

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-05
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("expenses", sa.Column("currency", sa.String(3), nullable=False))
    op.drop_column("expenses", "amount_cents")
    op.add_column("expenses", sa.Column("amount_minor", sa.BigInteger(), nullable=False))


def downgrade() -> None:
    pass
