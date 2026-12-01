"""Add serving size, package quantity, analysis_tags, and serving_nutriments to product_cache.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-02 00:15:00.000000
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("product_cache") as batch_op:
        batch_op.add_column(sa.Column("serving_size", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("serving_quantity", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("package_quantity", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("package_quantity_g", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("analysis_tags", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("serving_nutriments", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("product_cache") as batch_op:
        batch_op.drop_column("serving_nutriments")
        batch_op.drop_column("analysis_tags")
        batch_op.drop_column("package_quantity_g")
        batch_op.drop_column("package_quantity")
        batch_op.drop_column("serving_quantity")
        batch_op.drop_column("serving_size")
