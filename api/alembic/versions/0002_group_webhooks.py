"""group webhooks

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-04
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("groups", sa.Column("webhook_url", sa.String(500), nullable=True))
    op.add_column("groups", sa.Column("webhook_secret", sa.String(64), nullable=True))


def downgrade() -> None:
    op.drop_column("groups", "webhook_secret")
    op.drop_column("groups", "webhook_url")
