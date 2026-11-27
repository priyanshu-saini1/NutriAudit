"""0002 add pg_trgm indexes (PostgreSQL only, no-op on SQLite)

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-26
"""
from __future__ import annotations

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def _is_postgres() -> bool:
    bind = op.get_bind()
    return bind.dialect.name == "postgresql"


def upgrade() -> None:
    if not _is_postgres():
        return

    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_product_name_trgm "
        "ON product_cache USING GIN (product_name gin_trgm_ops)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_brands_trgm "
        "ON product_cache USING GIN (brands gin_trgm_ops)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_barcode_prefix "
        "ON product_cache (barcode text_pattern_ops)"
    )


def downgrade() -> None:
    if not _is_postgres():
        return

    op.execute("DROP INDEX IF EXISTS idx_barcode_prefix")
    op.execute("DROP INDEX IF EXISTS idx_brands_trgm")
    op.execute("DROP INDEX IF EXISTS idx_product_name_trgm")
