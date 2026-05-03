"""
Integration tests for /api/v1/productos endpoints.

Each test is independent thanks to the db_session rollback fixture.
Tests verify status codes, response shapes, and business rule enforcement.
"""
import pytest
from httpx import AsyncClient

BASE = "/api/v1/productos"

pytestmark = pytest.mark.asyncio


# ── CREATE ────────────────────────────────────────────────────────────────────

async def test_create_producto_returns_201(client: AsyncClient):
    payload = {"nombre": "Laptop Pro", "descripcion": "Fast laptop", "precio": 1299.99}
    r = await client.post(BASE, json=payload)
    assert r.status_code == 201
    data = r.json()
    assert data["nombre"] == "Laptop Pro"
    assert float(data["precio"]) == 1299.99
    assert "id" in data
    assert "created_at" in data


async def test_create_duplicate_nombre_returns_409(client: AsyncClient):
    payload = {"nombre": "Tablet X", "precio": 499.00}
    await client.post(BASE, json=payload)
    r = await client.post(BASE, json=payload)
    assert r.status_code == 409
    assert r.json()["error_code"] == "PRODUCTO_DUPLICATE_NOMBRE"


async def test_create_negative_precio_returns_422(client: AsyncClient):
    r = await client.post(BASE, json={"nombre": "Bad Product", "precio": -10.00})
    assert r.status_code == 422


async def test_create_missing_required_field_returns_422(client: AsyncClient):
    r = await client.post(BASE, json={"descripcion": "No name or price"})
    assert r.status_code == 422
    body = r.json()
    assert body["error_code"] == "VALIDATION_ERROR"


# ── READ ──────────────────────────────────────────────────────────────────────

async def test_get_producto_returns_200(client: AsyncClient):
    r = await client.post(BASE, json={"nombre": "Monitor 4K", "precio": 349.00})
    pid = r.json()["id"]
    r2 = await client.get(f"{BASE}/{pid}")
    assert r2.status_code == 200
    assert r2.json()["id"] == pid


async def test_get_nonexistent_returns_404(client: AsyncClient):
    r = await client.get(f"{BASE}/99999")
    assert r.status_code == 404
    assert r.json()["error_code"] == "PRODUCTO_NOT_FOUND"


async def test_list_productos_returns_paginated_response(client: AsyncClient):
    for i in range(3):
        await client.post(BASE, json={"nombre": f"Item {i}", "precio": float(i * 10)})
    r = await client.get(f"{BASE}?skip=0&limit=2")
    assert r.status_code == 200
    body = r.json()
    assert "items" in body
    assert "total" in body
    assert "has_more" in body
    assert len(body["items"]) <= 2


# ── UPDATE ────────────────────────────────────────────────────────────────────

async def test_patch_producto_partial_update(client: AsyncClient):
    r = await client.post(BASE, json={"nombre": "Old Name", "precio": 100.00})
    pid = r.json()["id"]
    r2 = await client.patch(f"{BASE}/{pid}", json={"precio": 150.00})
    assert r2.status_code == 200
    assert float(r2.json()["precio"]) == 150.00
    assert r2.json()["nombre"] == "Old Name"  # unchanged


async def test_put_producto_full_replace(client: AsyncClient):
    r = await client.post(BASE, json={"nombre": "Original", "precio": 50.00})
    pid = r.json()["id"]
    r2 = await client.put(
        f"{BASE}/{pid}",
        json={"nombre": "Replaced", "descripcion": "New desc", "precio": 75.00},
    )
    assert r2.status_code == 200
    body = r2.json()
    assert body["nombre"] == "Replaced"
    assert body["descripcion"] == "New desc"


async def test_patch_nonexistent_returns_404(client: AsyncClient):
    r = await client.patch(f"{BASE}/88888", json={"precio": 10.00})
    assert r.status_code == 404


# ── DELETE ────────────────────────────────────────────────────────────────────

async def test_delete_producto_returns_204(client: AsyncClient):
    r = await client.post(BASE, json={"nombre": "To Delete", "precio": 1.00})
    pid = r.json()["id"]
    r2 = await client.delete(f"{BASE}/{pid}")
    assert r2.status_code == 204
    # Confirm it's gone
    r3 = await client.get(f"{BASE}/{pid}")
    assert r3.status_code == 404


async def test_delete_nonexistent_returns_404(client: AsyncClient):
    r = await client.delete(f"{BASE}/77777")
    assert r.status_code == 404
