"""expense receipts

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-03
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("expenses", sa.Column("receipt_path", sa.String(500), nullable=True))


def downgrade() -> None:
    op.drop_column("expenses", "receipt_path")
