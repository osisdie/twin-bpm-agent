"""Tests for the health endpoint."""

from httpx import AsyncClient


async def test_health_returns_200(client: AsyncClient):
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "status" in data
    assert "checks" in data
    assert "postgresql" in data["checks"]


async def test_health_has_version(client: AsyncClient):
    resp = await client.get("/api/v1/health")
    data = resp.json()
    assert "version" in data
    assert data["version"] == "0.1.0"
