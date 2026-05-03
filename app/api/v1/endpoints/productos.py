"""
Producto API Router — v1.

Endpoints:
  GET    /productos            → paginated list (with optional search)
  POST   /productos            → create
  GET    /productos/{id}       → read one
  PUT    /productos/{id}       → full replacement
  PATCH  /productos/{id}       → partial update
  DELETE /productos/{id}       → delete

Design choices:
  • The router only handles HTTP concerns: parsing, validation, status codes.
  • All business logic lives in ProductoService (Clean Architecture).
  • Dependency injection via FastAPI's Depends() keeps the router thin and testable.
  • OpenAPI docs are enriched with descriptions, responses, and examples.
"""
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.schemas.producto import (
    ErrorResponse,
    ProductoCreate,
    ProductoListResponse,
    ProductoRead,
    ProductoReplace,
    ProductoUpdate,
)
from app.services.producto_service import ProductoService

router = APIRouter(prefix="/productos", tags=["Productos"])


# ── Dependency ─────────────────────────────────────────────────────────────────

async def get_producto_service(
    db: AsyncSession = Depends(get_db),
) -> ProductoService:
    return ProductoService(db)


ServiceDep = Annotated[ProductoService, Depends(get_producto_service)]


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.get(
    "",
    response_model=ProductoListResponse,
    summary="List all productos",
    description=(
        "Returns a paginated list of productos. "
        "Results are cached in Redis for improved performance."
    ),
)
async def list_productos(
    service: ServiceDep,
    skip: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Max items per page"),
    search: Optional[str] = Query(
        default=None,
        min_length=1,
        max_length=100,
        description="Case-insensitive search on product name",
    ),
) -> ProductoListResponse:
    return await service.list_productos(skip=skip, limit=limit, search=search)


@router.post(
    "",
    response_model=ProductoRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new producto",
    responses={
        409: {"model": ErrorResponse, "description": "Name already exists"},
        422: {"model": ErrorResponse, "description": "Validation / business rule error"},
    },
)
async def create_producto(
    payload: ProductoCreate,
    service: ServiceDep,
) -> ProductoRead:
    return await service.create_producto(payload)


@router.get(
    "/{producto_id}",
    response_model=ProductoRead,
    summary="Get a producto by id",
    responses={
        200: {"description": "Producto found (may be served from Redis cache)"},
        404: {"model": ErrorResponse, "description": "Producto not found"},
    },
)
async def get_producto(
    producto_id: int,
    service: ServiceDep,
) -> ProductoRead:
    return await service.get_producto(producto_id)


@router.put(
    "/{producto_id}",
    response_model=ProductoRead,
    summary="Replace a producto (full update)",
    responses={
        404: {"model": ErrorResponse, "description": "Producto not found"},
        409: {"model": ErrorResponse, "description": "Name conflict"},
    },
)
async def replace_producto(
    producto_id: int,
    payload: ProductoReplace,
    service: ServiceDep,
) -> ProductoRead:
    return await service.replace_producto(producto_id, payload)


@router.patch(
    "/{producto_id}",
    response_model=ProductoRead,
    summary="Partially update a producto",
    responses={
        404: {"model": ErrorResponse, "description": "Producto not found"},
        409: {"model": ErrorResponse, "description": "Name conflict"},
    },
)
async def patch_producto(
    producto_id: int,
    payload: ProductoUpdate,
    service: ServiceDep,
) -> ProductoRead:
    return await service.patch_producto(producto_id, payload)


@router.delete(
    "/{producto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a producto",
    responses={
        204: {"description": "Deleted successfully"},
        404: {"model": ErrorResponse, "description": "Producto not found"},
    },
)
async def delete_producto(
    producto_id: int,
    service: ServiceDep,
) -> None:
    await service.delete_producto(producto_id)
