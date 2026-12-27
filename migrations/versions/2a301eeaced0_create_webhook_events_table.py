"""create webhook events table

Revision ID: 2a301eeaced0
Revises: a447d4e4ef9e
"""

from alembic import op
import sqlalchemy as sa

revision = "2a301eeaced0"
down_revision = "a447d4e4ef9e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "webhook_events",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("event_id", sa.String(255), nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.create_index(
        "ix_webhook_events_event_id",
        "webhook_events",
        ["event_id"],
        unique=True,
    )

    op.create_index(
        "ix_webhook_events_id",
        "webhook_events",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_webhook_events_id", table_name="webhook_events")
    op.drop_index("ix_webhook_events_event_id", table_name="webhook_events")
    op.drop_table("webhook_events")
