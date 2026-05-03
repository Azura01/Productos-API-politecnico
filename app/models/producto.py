"""
Producto ORM model.

SQLAlchemy 2.x mapped class using the new DeclarativeBase style with
Python type annotations (Mapped / mapped_column).  This gives full
static-analysis support and eliminates boilerplate Column() repetition.

ACID guarantees:
  • Atomicity  → sessions are managed by get_db(); every request is a
                 single transaction that commits XOR rolls back.
  • Consistency → DB-level CHECK constraints + Pydantic validation in the
                 schema layer ensure data is always valid before it hits the DB.
  • Isolation  → asyncpg uses READ COMMITTED by default; the connection pool
                 never shares a session between concurrent requests.
  • Durability → PostgreSQL's WAL guarantees committed writes survive crashes.
"""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Producto(Base):
    """Maps to the `productos` table.

    Columns
    -------
    id          SERIAL PRIMARY KEY — auto-incremented surrogate key.
    nombre      VARCHAR(255) NOT NULL UNIQUE — product name.
    descripcion TEXT — optional free-text description.
    precio      NUMERIC(12, 2) NOT NULL — monetary value; NUMERIC avoids
                floating-point rounding errors (ACID / Consistency).
    created_at  TIMESTAMPTZ — set once at insert by the DB server.
    updated_at  TIMESTAMPTZ — updated on every write by the DB server.
    """

    __tablename__ = "productos"

    __table_args__ = (
        CheckConstraint("precio >= 0", name="ck_productos_precio_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    nombre: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique product name",
    )

    descripcion: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Free-text product description",
    )

    precio: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
        comment="Product price; non-negative enforced by CHECK constraint",
    )

    created_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=func.now(),
        comment="Row creation timestamp (set by DB)",
    )

    updated_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="Row last-update timestamp (maintained by DB)",
    )

    def __repr__(self) -> str:
        return (
            f"Producto(id={self.id!r}, nombre={self.nombre!r}, "
            f"precio={self.precio!r})"
        )
