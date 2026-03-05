"""Health check and metrics endpoints."""

import time
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models.entities import PipelineRun

router = APIRouter(tags=["health"])


@router.get("/api/v1/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    """Platform health status — checks DB, Redis, and pipeline status."""
    checks = {}

    # PostgreSQL
    try:
        t0 = time.monotonic()
        await db.execute(text("SELECT 1"))
        latency = round((time.monotonic() - t0) * 1000, 1)
        checks["postgresql"] = {"status": "healthy", "latency_ms": latency}
    except Exception as e:
        checks["postgresql"] = {"status": "unhealthy", "error": str(e)}

    # Redis
    try:
        import redis.asyncio as aioredis

        t0 = time.monotonic()
        r = aioredis.from_url(settings.REDIS_URL)
        await r.ping()
        latency = round((time.monotonic() - t0) * 1000, 1)
        checks["redis"] = {"status": "healthy", "latency_ms": latency}
        await r.aclose()
    except Exception as e:
        checks["redis"] = {"status": "unhealthy", "error": str(e)}

    # Pipeline summary
    try:
        running = (
            await db.execute(
                select(func.count(PipelineRun.id)).where(PipelineRun.status == "running")
            )
        ).scalar() or 0
        failed_recent = (
            await db.execute(
                select(func.count(PipelineRun.id)).where(PipelineRun.status == "failed")
            )
        ).scalar() or 0
        checks["pipelines"] = {
            "status": "healthy",
            "running": running,
            "recent_failures": failed_recent,
        }
    except Exception as e:
        checks["pipelines"] = {"status": "unknown", "error": str(e)}

    overall = (
        "healthy" if all(c.get("status") == "healthy" for c in checks.values()) else "degraded"
    )

    return {
        "status": overall,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "timestamp": datetime.utcnow().isoformat(),
        "checks": checks,
    }
