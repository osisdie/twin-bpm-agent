"""Tests for dashboard and catalog endpoints."""

from httpx import AsyncClient


async def test_dashboard_stats(client: AsyncClient):
    resp = await client.get("/api/v1/dashboard/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_products" in data
    assert "total_customers" in data
    assert "total_revenue" in data
    assert "avg_quality_score" in data


async def test_quality_report(client: AsyncClient):
    resp = await client.get("/api/v1/quality/report")
    assert resp.status_code == 200
    data = resp.json()
    assert "reports" in data
    assert "quarantine_count" in data


async def test_pipelines(client: AsyncClient):
    resp = await client.get("/api/v1/pipelines")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


async def test_catalog_search_all(client: AsyncClient):
    resp = await client.get("/api/v1/catalog/search", params={"q": ""})
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) == 6  # 6 entity types


async def test_catalog_search_filtered(client: AsyncClient):
    resp = await client.get("/api/v1/catalog/search", params={"q": "product"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["entity_type"] == "product"
