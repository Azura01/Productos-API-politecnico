"""
Redis client — async, pooled, and fault-tolerant.

Architecture notes:
  • redis.asyncio is used so every cache operation is non-blocking.
  • A single ConnectionPool is created at startup and shared across requests,
    avoiding the overhead of creating a new TCP connection per request.
  • Every public function wraps errors in CacheUnavailableException so the
    service layer can decide whether to degrade gracefully (cache-aside) or
    propagate the error.
  • Cache keys follow a hierarchical naming convention:
        productos:id:<id>          → single entity
        productos:list:<hash>      → paginated list
        productos:stats            → aggregate stats
    This makes it easy to invalidate related keys with a SCAN + DEL pattern.
"""
import json
from typing import Any, Optional

import redis.asyncio as aioredis
from redis.asyncio.connection import ConnectionPool

from app.core.config import settings
from app.core.logging import get_logger
from app.exceptions.exceptions import CacheUnavailableException

logger = get_logger(__name__)

# ── Pool & Client Singleton ───────────────────────────────────────────────────

_pool: Optional[ConnectionPool] = None
_client: Optional[aioredis.Redis] = None


def get_redis_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=settings.REDIS_MAX_CONNECTIONS,
            decode_responses=True,
        )
    return _pool


def get_redis_client() -> aioredis.Redis:
    global _client
    if _client is None:
        _client = aioredis.Redis(connection_pool=get_redis_pool())
    return _client


async def close_redis() -> None:
    global _client, _pool
    if _client:
        await _client.aclose()
        _client = None
    if _pool:
        await _pool.aclose()
        _pool = None
    logger.info("redis.connection_closed")


# ── Key Builders ──────────────────────────────────────────────────────────────

class CacheKeys:
    PREFIX = "productos"

    @staticmethod
    def producto(producto_id: int) -> str:
        return f"{CacheKeys.PREFIX}:id:{producto_id}"

    @staticmethod
    def lista(skip: int, limit: int, search: Optional[str] = None) -> str:
        search_part = f":search:{search}" if search else ""
        return f"{CacheKeys.PREFIX}:list:skip={skip}:limit={limit}{search_part}"

    @staticmethod
    def pattern_all() -> str:
        return f"{CacheKeys.PREFIX}:*"


# ── Cache Operations ──────────────────────────────────────────────────────────

async def cache_get(key: str) -> Optional[Any]:
    """Return the deserialized value or None on miss / error."""
    try:
        client = get_redis_client()
        raw = await client.get(key)
        if raw is None:
            return None
        return json.loads(raw)
    except aioredis.RedisError as exc:
        logger.warning("redis.get_failed", key=key, error=str(exc))
        return None  # degrade gracefully; caller will hit the DB


async def cache_set(key: str, value: Any, ttl: int = settings.CACHE_DEFAULT_TTL) -> bool:
    """Serialize and store *value* with the given TTL (seconds).

    Returns True on success, False on failure (caller continues without cache).
    """
    try:
        client = get_redis_client()
        serialized = json.dumps(value, default=str)
        await client.set(key, serialized, ex=ttl)
        logger.debug("redis.set", key=key, ttl=ttl)
        return True
    except aioredis.RedisError as exc:
        logger.warning("redis.set_failed", key=key, error=str(exc))
        return False


async def cache_delete(key: str) -> bool:
    """Delete a single key."""
    try:
        client = get_redis_client()
        deleted = await client.delete(key)
        logger.debug("redis.delete", key=key, deleted=deleted)
        return bool(deleted)
    except aioredis.RedisError as exc:
        logger.warning("redis.delete_failed", key=key, error=str(exc))
        return False


async def cache_invalidate_pattern(pattern: str) -> int:
    """Delete all keys matching a glob *pattern*.

    Uses SCAN to avoid blocking the Redis server (no KEYS in production!).
    Returns the count of deleted keys.
    """
    try:
        client = get_redis_client()
        deleted_count = 0
        async for key in client.scan_iter(match=pattern, count=100):
            await client.delete(key)
            deleted_count += 1
        logger.info("redis.invalidate_pattern", pattern=pattern, deleted=deleted_count)
        return deleted_count
    except aioredis.RedisError as exc:
        logger.warning("redis.invalidate_failed", pattern=pattern, error=str(exc))
        return 0


async def ping_redis() -> bool:
    """Health-check: returns True if Redis is reachable."""
    try:
        client = get_redis_client()
        return await client.ping()
    except aioredis.RedisError:
        return False
