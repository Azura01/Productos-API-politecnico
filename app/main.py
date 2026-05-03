"""
Application factory.

Builds and configures the FastAPI application instance following the
factory pattern, which makes it easy to create isolated instances for
testing (no global state pollution).

Lifespan context manager (asynccontextmanager):
  Replaces the deprecated on_startup / on_shutdown event handlers.
  Runs DB table creation and Redis warm-up before the first request,
  and gracefully tears down connections on shutdown.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.productos import router as productos_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.database import create_tables, dispose_engine
from app.db.redis_client import close_redis, get_redis_client
from app.exceptions.exceptions import AppBaseException
from app.middleware.exception_handlers import (
    RequestLoggingMiddleware,
    app_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup → yield → shutdown."""
    configure_logging()
    logger.info(
        "app.startup",
        name=settings.APP_NAME,
        version=settings.APP_VERSION,
        env=settings.APP_ENV,
    )

    # Database: create tables (use Alembic in production)
    await create_tables()

    # Redis: establish pool eagerly so the first request isn't slow
    get_redis_client()
    logger.info("redis.pool_ready")

    yield  # ← application is running

    # Graceful shutdown
    logger.info("app.shutdown")
    await dispose_engine()
    await close_redis()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "REST API for managing Productos. "
            "Built with FastAPI + SQLAlchemy (PostgreSQL) + Redis cache. "
            "Follows Clean Architecture, SOLID, and ACID principles."
        ),
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # ── Middleware (applied in reverse order) ─────────────────────────────────
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=settings.ALLOWED_METHODS,
        allow_headers=settings.ALLOWED_HEADERS,
    )

    # ── Exception Handlers ────────────────────────────────────────────────────
    app.add_exception_handler(AppBaseException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(health_router)
    app.include_router(productos_router, prefix=settings.API_V1_PREFIX)

    return app


# The ASGI application instance (referenced by uvicorn)
app = create_app()
