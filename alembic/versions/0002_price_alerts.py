"""price_alerts

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-21
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "price_alerts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.func.gen_random_uuid(),
        ),
        sa.Column("symbol", sa.String(16), nullable=False),
        sa.Column("direction", sa.String(5), nullable=False),
        sa.Column("target", sa.Numeric(18, 4), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("triggered_at", sa.DateTime(timezone=True)),
        sa.Column("triggered_price", sa.Numeric(18, 4)),
        sa.CheckConstraint("direction IN ('above', 'below')", name="price_alerts_direction"),
    )


def downgrade() -> None:
    op.drop_table("price_alerts")
