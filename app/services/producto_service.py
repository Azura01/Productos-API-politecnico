"""
ProductoService — Business Logic Layer.

Responsibilities:
  • Orchestrates repository calls + cache operations.
  • Enforces business rules (unique name, non-negative price).
  • Raises domain exceptions; never returns HTTP status codes.
  • Implements the Cache-Aside pattern with Redis:
      READ:  check cache → hit? return. miss? fetch DB → populate cache → return.
      WRITE: update DB → invalidate affected cache keys.

SOLID – Open/Closed:
  Adding a new business rule (e.g., price ceiling) only requires adding a
  validator method here, with zero changes to the router or repository.

SOLID – Dependency Inversion:
  Service depends on ProductoRepositoryProtocol (abstract), injected at
  construction time, making unit-testing trivial.
"""
from decimal import Decimal
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.db.redis_client import (
    CacheKeys,
    cache_delete,
    cache_get,
    cache_invalidate_pattern,
    cache_set,
)
from app.exceptions.exceptions import (
    PrecioNegativoException,
    ProductoDuplicateNombreException,
    ProductoNotFoundException,
)
from app.repositories.producto_repository import SQLAlchemyProductoRepository
from app.schemas.producto import (
    ProductoCreate,
    ProductoListResponse,
    ProductoRead,
    ProductoReplace,
    ProductoUpdate,
)

logger = get_logger(__name__)


class ProductoService:
    def __init__(self, db: AsyncSession) -> None:
        self._repo = SQLAlchemyProductoRepository(db)

    # ── Helpers ───────────────────────────────────────────────────────────────

    async def _invalidate_producto_caches(self, producto_id: Optional[int] = None) -> None:
        """Bust all list caches and, optionally, a specific entity cache."""
        await cache_invalidate_pattern(f"{CacheKeys.PREFIX}:list:*")
        if producto_id is not None:
            await cache_delete(CacheKeys.producto(producto_id))

    # ── GET one ───────────────────────────────────────────────────────────────

    async def get_producto(self, producto_id: int) -> ProductoRead:
        """Return a Producto by id; cache-aside with per-entity TTL."""
        cache_key = CacheKeys.producto(producto_id)

        # 1. Cache hit?
        cached = await cache_get(cache_key)
        if cached:
            logger.debug("cache.hit", key=cache_key)
            return ProductoRead(**cached)

        # 2. Cache miss → DB
        logger.debug("cache.miss", key=cache_key)
        producto = await self._repo.get_by_id(producto_id)
        if producto is None:
            raise ProductoNotFoundException(producto_id)

        schema = ProductoRead.model_validate(producto)

        # 3. Populate cache (fire-and-forget; failure is non-critical)
        await cache_set(cache_key, schema.model_dump(), ttl=settings.CACHE_PRODUCTO_TTL)

        return schema

    # ── GET list ──────────────────────────────────────────────────────────────

    async def list_productos(
        self,
        skip: int = 0,
        limit: int = 20,
        search: Optional[str] = None,
    ) -> ProductoListResponse:
        """Return a paginated list; cache the full response object."""
        cache_key = CacheKeys.lista(skip, limit, search)

        cached = await cache_get(cache_key)
        if cached:
            logger.debug("cache.hit", key=cache_key)
            return ProductoListResponse(**cached)

        logger.debug("cache.miss", key=cache_key)
        items, total = await self._repo.get_all(skip=skip, limit=limit, search=search)
        schemas = [ProductoRead.model_validate(p) for p in items]
        response = ProductoListResponse.build(schemas, total, skip, limit)

        await cache_set(
            cache_key,
            response.model_dump(),
            ttl=settings.CACHE_LIST_TTL,
        )

        return response

    # ── CREATE ────────────────────────────────────────────────────────────────

    async def create_producto(self, payload: ProductoCreate) -> ProductoRead:
        """Create a new Producto after validating business rules."""
        # BR-1: price must be non-negative (belt-and-suspenders; Pydantic also checks)
        if payload.precio < 0:
            raise PrecioNegativoException(float(payload.precio))

        # BR-2: name must be unique
        existing = await self._repo.get_by_nombre(payload.nombre)
        if existing:
            raise ProductoDuplicateNombreException(payload.nombre)

        producto = await self._repo.create(
            nombre=payload.nombre,
            descripcion=payload.descripcion,
            precio=payload.precio,
        )
        logger.info("producto.created", id=producto.id, nombre=producto.nombre)

        # Invalidate list caches so next list request reflects the new row
        await self._invalidate_producto_caches()

        return ProductoRead.model_validate(producto)

    # ── PATCH ─────────────────────────────────────────────────────────────────

    async def patch_producto(
        self, producto_id: int, payload: ProductoUpdate
    ) -> ProductoRead:
        """Partial update — only supplied fields are changed."""
        if not payload.has_changes():
            # Nothing to do; return current state
            return await self.get_producto(producto_id)

        producto = await self._repo.get_by_id(producto_id)
        if producto is None:
            raise ProductoNotFoundException(producto_id)

        if payload.precio is not None and payload.precio < 0:
            raise PrecioNegativoException(float(payload.precio))

        if payload.nombre is not None and payload.nombre != producto.nombre:
            existing = await self._repo.get_by_nombre(payload.nombre)
            if existing:
                raise ProductoDuplicateNombreException(payload.nombre)

        updated = await self._repo.update(
            producto,
            nombre=payload.nombre,
            descripcion=payload.descripcion,
            precio=payload.precio,
        )
        logger.info("producto.patched", id=producto_id)
        await self._invalidate_producto_caches(producto_id)

        return ProductoRead.model_validate(updated)

    # ── PUT ───────────────────────────────────────────────────────────────────

    async def replace_producto(
        self, producto_id: int, payload: ProductoReplace
    ) -> ProductoRead:
        """Full replacement — all fields are set to payload values."""
        producto = await self._repo.get_by_id(producto_id)
        if producto is None:
            raise ProductoNotFoundException(producto_id)

        if payload.precio < 0:
            raise PrecioNegativoException(float(payload.precio))

        if payload.nombre != producto.nombre:
            existing = await self._repo.get_by_nombre(payload.nombre)
            if existing:
                raise ProductoDuplicateNombreException(payload.nombre)

        replaced = await self._repo.replace(
            producto,
            nombre=payload.nombre,
            descripcion=payload.descripcion,
            precio=payload.precio,
        )
        logger.info("producto.replaced", id=producto_id)
        await self._invalidate_producto_caches(producto_id)

        return ProductoRead.model_validate(replaced)

    # ── DELETE ────────────────────────────────────────────────────────────────

    async def delete_producto(self, producto_id: int) -> None:
        """Delete a Producto; raises 404 if it doesn't exist."""
        producto = await self._repo.get_by_id(producto_id)
        if producto is None:
            raise ProductoNotFoundException(producto_id)

        await self._repo.delete(producto)
        logger.info("producto.deleted", id=producto_id)
        await self._invalidate_producto_caches(producto_id)
