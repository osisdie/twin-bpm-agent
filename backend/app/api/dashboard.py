"""Dashboard & monitoring endpoints."""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.entities import (
    Channel,
    Customer,
    DataQualityReport,
    Employee,
    Inventory,
    Order,
    PipelineRun,
    Product,
    QuarantineRecord,
)
from app.schemas.entities import CatalogEntry, DashboardStats, DataQualityOut, PipelineRunOut

router = APIRouter(prefix="/api/v1", tags=["dashboard"])


@router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Aggregate dashboard statistics for the TwinBPM platform."""
    total_products = (await db.execute(select(func.count(Product.id)))).scalar() or 0
    total_customers = (await db.execute(select(func.count(Customer.id)))).scalar() or 0
    total_orders = (await db.execute(select(func.count(Order.id)))).scalar() or 0
    total_channels = (await db.execute(select(func.count(Channel.id)))).scalar() or 0
    total_employees = (await db.execute(select(func.count(Employee.id)))).scalar() or 0
    total_inventory = (await db.execute(select(func.count(Inventory.id)))).scalar() or 0
    total_revenue = (
        await db.execute(select(func.coalesce(func.sum(Order.total_amount), 0)))
    ).scalar() or 0

    # Average quality score
    avg_q = await db.execute(
        select(
            func.avg(
                (
                    DataQualityReport.completeness_score
                    + DataQualityReport.accuracy_score
                    + DataQualityReport.freshness_score
                )
                / 3
            )
        )
    )
    avg_quality = avg_q.scalar() or 0

    # Active pipelines
    active_count = (
        await db.execute(select(func.count(PipelineRun.id)).where(PipelineRun.status == "running"))
    ).scalar() or 0

    # Recent pipeline runs
    recent = await db.execute(select(PipelineRun).order_by(PipelineRun.started_at.desc()).limit(10))
    recent_runs = [PipelineRunOut.model_validate(r) for r in recent.scalars().all()]

    # Quality by entity
    quality = await db.execute(
        select(DataQualityReport).order_by(DataQualityReport.checked_at.desc()).limit(6)
    )
    quality_list = [DataQualityOut.model_validate(r) for r in quality.scalars().all()]

    return DashboardStats(
        total_products=total_products,
        total_customers=total_customers,
        total_orders=total_orders,
        total_channels=total_channels,
        total_employees=total_employees,
        total_inventory_items=total_inventory,
        total_revenue=round(total_revenue, 2),
        avg_quality_score=round(avg_quality, 1),
        active_pipelines=active_count,
        recent_pipeline_runs=recent_runs,
        quality_by_entity=quality_list,
    )


@router.get("/quality/report")
async def get_quality_report(db: AsyncSession = Depends(get_db)):
    """Get latest data quality reports for all entity types, including quarantine count."""
    result = await db.execute(
        select(DataQualityReport).order_by(DataQualityReport.checked_at.desc()).limit(20)
    )
    reports = [DataQualityOut.model_validate(r) for r in result.scalars().all()]

    quarantine_count = (await db.execute(select(func.count(QuarantineRecord.id)))).scalar() or 0

    return {
        "reports": reports,
        "quarantine_count": quarantine_count,
    }


@router.get("/pipelines")
async def get_pipelines(
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Get pipeline run history."""
    query = select(PipelineRun).order_by(PipelineRun.started_at.desc()).limit(50)
    if status:
        query = query.where(PipelineRun.status == status)
    result = await db.execute(query)
    return [PipelineRunOut.model_validate(r) for r in result.scalars().all()]


# ── Catalog / Metadata search ──

CATALOG_META = {
    "product": {"owner": "Device Engineering", "source_systems": ["ERP", "CMDB"]},
    "customer": {"owner": "Account Governance", "source_systems": ["IoT Gateway", "ERP"]},
    "order": {"owner": "Transaction Lineage", "source_systems": ["ERP"]},
    "channel": {"owner": "Distribution Ops", "source_systems": ["IoT Gateway"]},
    "employee": {"owner": "Identity Governance", "source_systems": ["Edge Nodes"]},
    "inventory": {"owner": "Asset Management", "source_systems": ["ERP"]},
}

CATALOG_MODELS = {
    "product": Product,
    "customer": Customer,
    "order": Order,
    "channel": Channel,
    "employee": Employee,
    "inventory": Inventory,
}


@router.get("/catalog/search")
async def catalog_search(
    q: str = Query("", min_length=0),
    db: AsyncSession = Depends(get_db),
):
    """Search the data catalog — returns entity metadata, record counts, freshness."""
    results: list[dict] = []
    now = datetime.utcnow()

    for etype, model in CATALOG_MODELS.items():
        if q and q.lower() not in etype:
            continue

        count = (await db.execute(select(func.count(model.id)))).scalar() or 0
        meta = CATALOG_META.get(etype, {})

        # Freshness: check latest updated_at if available
        freshness = "unknown"
        if hasattr(model, "updated_at"):
            latest = (await db.execute(select(func.max(model.updated_at)))).scalar()
            if latest:
                delta = now - latest
                if delta < timedelta(hours=1):
                    freshness = "real-time"
                elif delta < timedelta(hours=24):
                    freshness = "recent"
                else:
                    freshness = f"{delta.days}d ago"

        results.append(
            CatalogEntry(
                entity_type=etype,
                record_count=count,
                source_systems=meta.get("source_systems", []),
                freshness=freshness,
                owner=meta.get("owner", "unknown"),
            ).model_dump()
        )

    return results
