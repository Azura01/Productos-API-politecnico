"""
Global exception handlers and middleware.

Centralises error serialisation so every part of the application
raises a domain exception and the handler converts it to the
standardised ErrorResponse JSON shape.  This follows the
Single Responsibility principle: routers never build error responses.

Registered exceptions:
  AppBaseException   → any custom domain error → its own status code.
  RequestValidationError → Pydantic validation failures → 422.
  Exception          → unhandled errors → 500 (details hidden in prod).
"""
import time
import uuid

from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.core.config import settings
from app.core.logging import get_logger
from app.exceptions.exceptions import AppBaseException

logger = get_logger(__name__)


# ── Exception Handlers ────────────────────────────────────────────────────────

async def app_exception_handler(request: Request, exc: AppBaseException) -> JSONResponse:
    """Convert domain exceptions to structured JSON responses."""
    logger.warning(
        "domain_exception",
        error_code=exc.error_code,
        message=exc.message,
        path=str(request.url),
        status_code=exc.status_code,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict(),
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Format Pydantic validation errors in the project's standard shape."""
    errors = []
    for err in exc.errors():
        errors.append(
            {
                "field": ".".join(str(loc) for loc in err["loc"]),
                "message": err["msg"],
                "type": err["type"],
            }
        )

    logger.warning(
        "validation_error",
        path=str(request.url),
        errors=errors,
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error_code": "VALIDATION_ERROR",
            "message": "Request payload validation failed",
            "details": {"errors": errors},
        },
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all: log the full traceback and return a safe 500."""
    logger.exception(
        "unhandled_exception",
        path=str(request.url),
        exc_info=exc,
    )
    # Never expose internal error details in production
    detail = str(exc) if settings.DEBUG else "An internal server error occurred"
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error_code": "INTERNAL_ERROR",
            "message": detail,
        },
    )


# ── Request Logging Middleware ─────────────────────────────────────────────────

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every incoming request with timing and correlation ID."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = str(uuid.uuid4())
        start = time.perf_counter()

        logger.info(
            "http.request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            client=request.client.host if request.client else "unknown",
        )

        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        logger.info(
            "http.response",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )

        # Attach correlation id to the response for tracing
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = str(duration_ms)
        return response
