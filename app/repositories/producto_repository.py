"""
ProductoRepository — the Data Access Layer (DAL).

Responsibilities:
  • Encapsulates ALL SQLAlchemy queries behind a clean interface.
  • The service layer talks to this interface, never to SQLAlchemy directly.
  • This makes the service layer testable without a real DB (just swap the repo).

SOLID – Dependency Inversion:
  Services depend on the abstract ProductoRepositoryProtocol, not the
  concrete SQLAlchemyProductoRepository, so swapping the DB is a one-file change.

SOLID – Single Responsibility:
  This class only does DB I/O — no business logic, no caching.
"""
from decimal import Decimal
from typing import List, Optional, Protocol, Tuple, runtime_checkable

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.producto import Producto


# ── Abstract interface (for DI / testing) ─────────────────────────────────────

@runtime_checkable
class ProductoRepositoryProtocol(Protocol):
    async def get_by_id(self, producto_id: int) -> Optional[Producto]: ...
    async def get_by_nombre(self, nombre: str) -> Optional[Producto]: ...
    async def get_all(
        self, skip: int, limit: int, search: Optional[str]
    ) -> Tuple[List[Producto], int]: ...
    async def create(
        self,
        nombre: str,
        descripcion: Optional[str],
        precio: Decimal,
    ) -> Producto: ...
    async def update(
        self,
        producto: Producto,
        nombre: Optional[str],
        descripcion: Optional[str],
        precio: Optional[Decimal],
    ) -> Producto: ...
    async def delete(self, producto: Producto) -> None: ...


# ── Concrete SQLAlchemy implementation ────────────────────────────────────────

class SQLAlchemyProductoRepository:
    """PostgreSQL / asyncpg-backed implementation using SQLAlchemy 2.x async."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_by_id(self, producto_id: int) -> Optional[Producto]:
        """SELECT … WHERE id = :id."""
        stmt = select(Producto).where(Producto.id == producto_id)
        result = await self._db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_nombre(self, nombre: str) -> Optional[Producto]:
        """SELECT … WHERE nombre = :nombre (unique index lookup)."""
        stmt = select(Producto).where(Producto.nombre == nombre)
        result = await self._db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
        search: Optional[str] = None,
    ) -> Tuple[List[Producto], int]:
        """Return a paginated list and the total matching count.

        Uses ILIKE for case-insensitive name search.
        Two queries are issued inside the same transaction:
          1. COUNT(*) for pagination metadata.
          2. SELECT with LIMIT / OFFSET for the actual page.
        """
        base_stmt = select(Producto)

        if search:
            pattern = f"%{search}%"
            base_stmt = base_stmt.where(Producto.nombre.ilike(pattern))

        # Total count (no LIMIT/OFFSET)
        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total_result = await self._db.execute(count_stmt)
        total: int = total_result.scalar_one()

        # Paginated rows
        rows_stmt = (
            base_stmt
            .order_by(Producto.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        rows_result = await self._db.execute(rows_stmt)
        items: List[Producto] = list(rows_result.scalars().all())

        return items, total

    async def create(
        self,
        nombre: str,
        descripcion: Optional[str],
        precio: Decimal,
    ) -> Producto:
        """INSERT a new Producto and flush to get the DB-generated id."""
        producto = Producto(nombre=nombre, descripcion=descripcion, precio=precio)
        self._db.add(producto)
        await self._db.flush()          # sends INSERT; id is now populated
        await self._db.refresh(producto)  # loads server-default timestamps
        return producto

    async def update(
        self,
        producto: Producto,
        nombre: Optional[str] = None,
        descripcion: Optional[str] = None,
        precio: Optional[Decimal] = None,
    ) -> Producto:
        """Apply a partial UPDATE; only non-None fields are changed."""
        if nombre is not None:
            producto.nombre = nombre
        if descripcion is not None:
            producto.descripcion = descripcion
        if precio is not None:
            producto.precio = precio

        await self._db.flush()
        await self._db.refresh(producto)
        return producto

    async def replace(
        self,
        producto: Producto,
        nombre: str,
        descripcion: Optional[str],
        precio: Decimal,
    ) -> Producto:
        """Full replacement (PUT semantics)."""
        producto.nombre = nombre
        producto.descripcion = descripcion
        producto.precio = precio
        await self._db.flush()
        await self._db.refresh(producto)
        return producto

    async def delete(self, producto: Producto) -> None:
        """DELETE the given row."""
        await self._db.delete(producto)
        await self._db.flush()
