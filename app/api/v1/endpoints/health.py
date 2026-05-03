"""
Health-check endpoint.

Used by load-balancers, container orchestrators (Kubernetes liveness /
readiness probes), and monitoring tools to verify the service is operational.

Returns:
  200 → application, database, and Redis are all healthy.
  503 → one or more downstream dependencies are degraded.
"""
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import settings
from app.db.database import AsyncSessionFactory
from app.db.redis_client import ping_redis
from app.schemas.producto import HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Application health check",
)
async def health_check() -> JSONResponse:
    # Check database
    db_status = "ok"
    try:
        async with AsyncSessionFactory() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        db_status = "degraded"

    # Check Redis
    redis_ok = await ping_redis()
    redis_status = "ok" if redis_ok else "degraded"

    overall_ok = db_status == "ok" and redis_status == "ok"
    http_status = status.HTTP_200_OK if overall_ok else status.HTTP_503_SERVICE_UNAVAILABLE

    return JSONResponse(
        status_code=http_status,
        content={
            "status": "ok" if overall_ok else "degraded",
            "version": settings.APP_VERSION,
            "database": db_status,
            "redis": redis_status,
        },
    )
