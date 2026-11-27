"""SQLAlchemy ORM models for NutriAudit."""
from __future__ import annotations

import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    DateTime,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ProductCache(Base):
    """
    Stores products from seed CSV and live OFF API calls.
    Primary key: barcode (EAN-13 / EAN-8 / UPC).
    source: 'seed' | 'off_in' | 'off_world'
    """

    __tablename__ = "product_cache"

    barcode: Mapped[str] = mapped_column(String(20), primary_key=True)
    product_name: Mapped[str] = mapped_column(Text, nullable=False)
    brands: Mapped[str | None] = mapped_column(Text)
    ingredients_text: Mapped[str | None] = mapped_column(Text)
    category_tag: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(Text)
    nutriments: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    nova_group: Mapped[int | None] = mapped_column(SmallInteger)
    allergens_tags: Mapped[list | None] = mapped_column(JSON, default=list)
    labels_tags: Mapped[list | None] = mapped_column(JSON, default=list)
    source: Mapped[str] = mapped_column(String(10), default="seed")
    cached_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class AuditCache(Base):
    """
    Stores the most recent full audit result for a product.
    One row per barcode (upserted on re-audit).
    """

    __tablename__ = "audit_cache"

    # Integer PK works seamlessly with AUTOINCREMENT in both SQLite and PostgreSQL
    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    barcode: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    audit_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class SearchCache(Base):
    """
    Stores recent search result stubs keyed by query hash.
    TTL enforced in application layer (1 hour).
    """

    __tablename__ = "search_cache"

    query_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    page: Mapped[int] = mapped_column(SmallInteger, default=1)
    result_json: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
