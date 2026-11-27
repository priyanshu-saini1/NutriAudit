"""0001 initial schema

Revision ID: 0001
Revises:
Create Date: 2026-11-26
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "product_cache",
        sa.Column("barcode", sa.String(20), primary_key=True),
        sa.Column("product_name", sa.Text, nullable=False),
        sa.Column("brands", sa.Text),
        sa.Column("ingredients_text", sa.Text),
        sa.Column("category_tag", sa.Text),
        sa.Column("image_url", sa.Text),
        sa.Column("nutriments", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("nova_group", sa.SmallInteger),
        sa.Column("allergens_tags", sa.JSON, server_default="[]"),
        sa.Column("labels_tags", sa.JSON, server_default="[]"),
        sa.Column("source", sa.String(10), server_default="seed"),
        sa.Column(
            "cached_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "audit_cache",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("barcode", sa.String(20), nullable=False, unique=True),
        sa.Column("audit_json", sa.JSON, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "search_cache",
        sa.Column("query_hash", sa.String(64), primary_key=True),
        sa.Column("query_text", sa.Text, nullable=False),
        sa.Column("page", sa.SmallInteger, server_default="1"),
        sa.Column("result_json", sa.JSON, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_table("search_cache")
    op.drop_table("audit_cache")
    op.drop_table("product_cache")
