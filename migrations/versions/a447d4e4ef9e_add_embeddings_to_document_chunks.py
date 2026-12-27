"""add embeddings to document chunks

Revision ID: a447d4e4ef9e
Revises: 0f9fdb1d07b8
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector


# Revision identifiers
revision = "a447d4e4ef9e"
down_revision = "0f9fdb1d07b8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "document_chunks",
        sa.Column(
            "embedding",
            Vector(384),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column(
        "document_chunks",
        "embedding",
    )