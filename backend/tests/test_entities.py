"""Tests for entity CRUD endpoints."""

from httpx import AsyncClient


async def test_list_products_empty(client: AsyncClient):
    resp = await client.get("/api/v1/entities/product")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0
    assert data["items"] == []


async def test_list_unknown_entity_returns_404(client: AsyncClient):
    resp = await client.get("/api/v1/entities/spaceship")
    assert resp.status_code == 404


async def test_get_entity_not_found(client: AsyncClient):
    resp = await client.get("/api/v1/entities/product/00000000-0000-0000-0000-000000000001")
    assert resp.status_code == 404


async def test_search_empty_db(client: AsyncClient):
    resp = await client.post("/search", params={"q": "test"})
    # Should be under /api/v1/search
    resp = await client.post("/api/v1/search", params={"q": "test"})
    assert resp.status_code == 200


async def test_feature_vector_not_found(client: AsyncClient):
    resp = await client.get("/api/v1/features/00000000-0000-0000-0000-000000000001")
    assert resp.status_code == 404
