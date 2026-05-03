"""
Pydantic v2 schemas for the Producto resource.

Separation of concerns:
  • ProductoCreate  → validates incoming POST payloads.
  • ProductoUpdate  → all fields optional for PATCH semantics.
  • ProductoReplace → all required for PUT (full replacement) semantics.
  • ProductoRead    → serializes ORM instances for responses; never exposes
                      internal DB columns that shouldn't leave the server.
  • ProductoListResponse → wraps a list + pagination metadata.

SOLID – Single Responsibility:
  Each schema class has exactly one reason to change.
"""
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ── Shared field constraints ───────────────────────────────────────────────────

_NOMBRE_FIELD = Field(
    min_length=1,
    max_length=255,
    examples=["Laptop Lenovo IdeaPad"],
    description="Unique product name (1–255 characters)",
)

_PRECIO_FIELD = Field(
    ge=0,
    decimal_places=2,
    examples=[1299.99],
    description="Product price; must be ≥ 0",
)


# ── Write schemas ─────────────────────────────────────────────────────────────

class ProductoCreate(BaseModel):
    """Schema for POST /productos."""

    nombre: str = _NOMBRE_FIELD
    descripcion: Optional[str] = Field(
        default=None,
        max_length=5000,
        examples=["High-performance laptop with 16 GB RAM"],
        description="Optional free-text description (max 5000 chars)",
    )
    precio: Decimal = _PRECIO_FIELD

    @field_validator("nombre")
    @classmethod
    def strip_nombre(cls, v: str) -> str:
        return v.strip()

    @field_validator("precio")
    @classmethod
    def validate_precio(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("precio must be non-negative")
        return round(v, 2)


class ProductoUpdate(BaseModel):
    """Schema for PATCH /productos/{id} — every field is optional."""

    nombre: Optional[str] = Field(default=None, min_length=1, max_length=255)
    descripcion: Optional[str] = Field(default=None, max_length=5000)
    precio: Optional[Decimal] = Field(default=None, ge=0, decimal_places=2)

    @field_validator("nombre")
    @classmethod
    def strip_nombre(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v is not None else v

    def has_changes(self) -> bool:
        """Return True if at least one field was provided."""
        return any(v is not None for v in self.model_dump().values())


class ProductoReplace(BaseModel):
    """Schema for PUT /productos/{id} — full replacement, all fields required."""

    nombre: str = _NOMBRE_FIELD
    descripcion: Optional[str] = Field(default=None, max_length=5000)
    precio: Decimal = _PRECIO_FIELD

    @field_validator("nombre")
    @classmethod
    def strip_nombre(cls, v: str) -> str:
        return v.strip()


# ── Read schema ───────────────────────────────────────────────────────────────

class ProductoRead(BaseModel):
    """Schema for all responses containing a Producto."""

    model_config = ConfigDict(from_attributes=True)  # enables ORM mode

    id: int
    nombre: str
    descripcion: Optional[str]
    precio: Decimal
    created_at: datetime
    updated_at: datetime


# ── Collection schema ──────────────────────────────────────────────────────────

class ProductoListResponse(BaseModel):
    """Paginated list wrapper — provides metadata for client-side pagination."""

    items: List[ProductoRead]
    total: int = Field(description="Total number of matching productos")
    skip: int = Field(description="Number of items skipped")
    limit: int = Field(description="Maximum items returned per page")
    has_more: bool = Field(description="True if more pages are available")

    @classmethod
    def build(
        cls,
        items: List[ProductoRead],
        total: int,
        skip: int,
        limit: int,
    ) -> "ProductoListResponse":
        return cls(
            items=items,
            total=total,
            skip=skip,
            limit=limit,
            has_more=(skip + len(items)) < total,
        )


# ── Health / Error schemas ─────────────────────────────────────────────────────

class ErrorResponse(BaseModel):
    """Standardized error payload returned by the global exception handler."""

    error_code: str = Field(examples=["PRODUCTO_NOT_FOUND"])
    message: str = Field(examples=["Producto with id=99 does not exist"])
    details: Optional[dict] = Field(default=None)


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    redis: str
