# Productos API

> **FastAPI · PostgreSQL (asyncpg + SQLAlchemy 2.x) · Redis · Clean Architecture**

REST API for full CRUD management of `Producto` entities with Redis caching,
structured logging, standardised error handling, and async I/O throughout.

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   HTTP Client                       │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP/JSON
┌──────────────────────▼──────────────────────────────┐
│              FastAPI Router  (api/v1/)               │
│   Handles HTTP: parsing, status codes, OpenAPI docs  │
└──────────────────────┬──────────────────────────────┘
                       │ Pydantic schemas
┌──────────────────────▼──────────────────────────────┐
│              Service Layer  (services/)              │
│   Business rules · Cache-Aside (Redis) · Logging     │
└───────────┬──────────────────────────┬──────────────┘
            │ SQL (SQLAlchemy)         │ Cache ops
┌───────────▼──────────┐  ┌───────────▼──────────────┐
│  Repository (DAL)    │  │  Redis Client             │
│  SQLAlchemy async    │  │  redis.asyncio + pool     │
└───────────┬──────────┘  └──────────────────────────┘
            │
┌───────────▼──────────┐
│   PostgreSQL (DB)    │
└──────────────────────┘
```

### Layers

| Layer | Folder | Responsibility |
|---|---|---|
| **Router** | `app/api/v1/endpoints/` | HTTP parsing, status codes, DI |
| **Service** | `app/services/` | Business rules, orchestration, caching |
| **Repository** | `app/repositories/` | DB queries only, no business logic |
| **Model** | `app/models/` | SQLAlchemy ORM class |
| **Schema** | `app/schemas/` | Pydantic request/response validation |
| **Exceptions** | `app/exceptions/` | Domain exception hierarchy |
| **Core** | `app/core/` | Config, logging |
| **DB** | `app/db/` | Engine, session factory, Redis client |

---

## Principles Applied

### SOLID
- **S**ingle Responsibility — each class/module has one job.
- **O**pen/Closed — add a business rule without touching the router.
- **L**iskov Substitution — `SQLAlchemyProductoRepository` satisfies `ProductoRepositoryProtocol`.
- **I**nterface Segregation — repository protocol exposes only the methods callers need.
- **D**ependency Inversion — services depend on abstractions, injected via FastAPI `Depends()`.

### ACID (PostgreSQL)
- **Atomicity** — each request is a single transaction (commit or rollback in `get_db()`).
- **Consistency** — DB CHECK constraints + Pydantic validators block invalid data at both layers.
- **Isolation** — `asyncpg` uses READ COMMITTED; sessions never shared between requests.
- **Durability** — PostgreSQL WAL guarantees committed writes survive crashes.

### Cache-Aside (Redis)
```
READ:  cache hit? → return | miss? → DB → cache → return
WRITE: DB update → invalidate affected keys
```
Keys follow a hierarchical pattern:
- `productos:id:<id>` — single entity (TTL: 120 s)
- `productos:list:skip=*:limit=*` — paginated lists (TTL: 60 s)

Pattern-based invalidation uses `SCAN` (never `KEYS`) to avoid Redis blocking.

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check (DB + Redis) |
| `GET` | `/api/v1/productos` | Paginated list (search, skip, limit) |
| `POST` | `/api/v1/productos` | Create |
| `GET` | `/api/v1/productos/{id}` | Read one |
| `PUT` | `/api/v1/productos/{id}` | Full replacement |
| `PATCH` | `/api/v1/productos/{id}` | Partial update |
| `DELETE` | `/api/v1/productos/{id}` | Delete |

Interactive docs: `http://localhost:8000/docs`

---

## Quick Start

### 1. Clone & configure

```bash
cp .env.example .env
# Edit .env with your DB / Redis URLs
```

### 2a. Docker (recommended)

```bash
docker compose up -d
```

### 2b. Local Python

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 3. Run tests

```bash
pip install aiosqlite pytest-asyncio pytest-cov
pytest
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://...` | PostgreSQL DSN |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis DSN |
| `APP_ENV` | `development` | `development` / `staging` / `production` |
| `DEBUG` | `false` | Enable SQL echo & verbose logs |
| `CACHE_PRODUCTO_TTL` | `120` | Per-entity cache TTL (seconds) |
| `CACHE_LIST_TTL` | `60` | List cache TTL (seconds) |

---

## Cloud Deployment Options

| Service | Use for |
|---|---|
| **Supabase** (free tier) | PostgreSQL with REST / auth extras |
| **Render** | Managed PostgreSQL |
| **Redis Cloud** | Managed Redis (free 30 MB tier) |
| **Railway** | One-click PostgreSQL + Redis |
| **Azure for Students** | SQL Server (change driver to `aiomssql`) |

---

## Error Responses

All errors return the same JSON shape:

```json
{
  "error_code": "PRODUCTO_NOT_FOUND",
  "message": "Producto with id=99 does not exist",
  "details": { "producto_id": 99 }
}
```

| HTTP | `error_code` | Trigger |
|---|---|---|
| 404 | `PRODUCTO_NOT_FOUND` | id not in DB |
| 409 | `PRODUCTO_DUPLICATE_NOMBRE` | name already exists |
| 422 | `VALIDATION_ERROR` | Pydantic schema failure |
| 422 | `PRECIO_NEGATIVO` | price < 0 |
| 429 | `RATE_LIMIT_EXCEEDED` | too many requests |
| 503 | `DATABASE_UNAVAILABLE` | DB unreachable |
| 503 | `CACHE_UNAVAILABLE` | Redis unreachable |
| 500 | `INTERNAL_ERROR` | unexpected error |
