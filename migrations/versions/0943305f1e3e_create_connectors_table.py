
"""create connectors table

Revision ID: 0943305f1e3e
Revises: 2a301eeaced0
"""

from alembic import op
import sqlalchemy as sa


revision = "0943305f1e3e"
down_revision = "2a301eeaced0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "connectors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_by",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column(
            "status",
            sa.String(length=30),
            nullable=False,
        ),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column(
            "last_sync_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id",
            "provider",
            "name",
            name="uq_connector_tenant_provider_name",
        ),
    )

    op.create_index(
        "ix_connectors_id",
        "connectors",
        ["id"],
    )

    op.create_index(
        "ix_connectors_tenant_id",
        "connectors",
        ["tenant_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_connectors_tenant_id", table_name="connectors")
    op.drop_index("ix_connectors_id", table_name="connectors")
    op.drop_table("connectors")
