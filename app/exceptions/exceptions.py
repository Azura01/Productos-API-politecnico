"""
Domain-specific exception hierarchy.

Every custom exception carries an HTTP status code, a machine-readable
error_code slug, and a human-readable message.  This keeps error handling
consistent across all layers: service → router → global handler.

Design principle (SOLID / Clean Architecture):
  - Exceptions are part of the DOMAIN layer.
  - HTTP details (status codes) live here too because this is a REST API;
    for a project with multiple transports (REST + gRPC) you'd separate them.
"""
from http import HTTPStatus
from typing import Any, Dict, Optional


class AppBaseException(Exception):
    """Root exception for all application errors.

    Attributes:
        message:    Human-readable description (returned to client).
        error_code: Machine-readable slug for client-side branching.
        status_code: HTTP status to return.
        details:    Optional extra context (validation errors, etc.).
    """

    message: str = "An unexpected error occurred"
    error_code: str = "INTERNAL_ERROR"
    status_code: int = HTTPStatus.INTERNAL_SERVER_ERROR

    def __init__(
        self,
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.message = message or self.__class__.message
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "error_code": self.error_code,
            "message": self.message,
        }
        if self.details:
            payload["details"] = self.details
        return payload


# ── 404 Not Found ─────────────────────────────────────────────────────────────

class ResourceNotFoundException(AppBaseException):
    message = "The requested resource was not found"
    error_code = "RESOURCE_NOT_FOUND"
    status_code = HTTPStatus.NOT_FOUND


class ProductoNotFoundException(ResourceNotFoundException):
    error_code = "PRODUCTO_NOT_FOUND"

    def __init__(self, producto_id: int) -> None:
        super().__init__(
            message=f"Producto with id={producto_id} does not exist",
            details={"producto_id": producto_id},
        )


# ── 409 Conflict ──────────────────────────────────────────────────────────────

class ResourceConflictException(AppBaseException):
    message = "A resource conflict occurred"
    error_code = "RESOURCE_CONFLICT"
    status_code = HTTPStatus.CONFLICT


class ProductoDuplicateNombreException(ResourceConflictException):
    error_code = "PRODUCTO_DUPLICATE_NOMBRE"

    def __init__(self, nombre: str) -> None:
        super().__init__(
            message=f"A producto named '{nombre}' already exists",
            details={"nombre": nombre},
        )


# ── 422 Unprocessable Entity ───────────────────────────────────────────────────

class BusinessRuleViolationException(AppBaseException):
    message = "The request violates a business rule"
    error_code = "BUSINESS_RULE_VIOLATION"
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY


class PrecioNegativoException(BusinessRuleViolationException):
    error_code = "PRECIO_NEGATIVO"

    def __init__(self, precio: float) -> None:
        super().__init__(
            message=f"Precio cannot be negative; received {precio}",
            details={"precio": precio},
        )


# ── 503 Service Unavailable ───────────────────────────────────────────────────

class ServiceUnavailableException(AppBaseException):
    message = "A downstream service is temporarily unavailable"
    error_code = "SERVICE_UNAVAILABLE"
    status_code = HTTPStatus.SERVICE_UNAVAILABLE


class CacheUnavailableException(ServiceUnavailableException):
    error_code = "CACHE_UNAVAILABLE"
    message = "Redis cache is temporarily unavailable"


class DatabaseUnavailableException(ServiceUnavailableException):
    error_code = "DATABASE_UNAVAILABLE"
    message = "Database is temporarily unavailable"


# ── 429 Too Many Requests ─────────────────────────────────────────────────────

class RateLimitExceededException(AppBaseException):
    message = "Rate limit exceeded. Please slow down."
    error_code = "RATE_LIMIT_EXCEEDED"
    status_code = HTTPStatus.TOO_MANY_REQUESTS
