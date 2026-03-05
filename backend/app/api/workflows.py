"""Agent workflow monitoring endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.entities import AgentWorkflowRun
from app.schemas.entities import WorkflowRunOut, WorkflowStatsOut

router = APIRouter(prefix="/api/v1/workflows", tags=["workflows"])


@router.get("/stats", response_model=WorkflowStatsOut)
async def get_workflow_stats(db: AsyncSession = Depends(get_db)):
    """Summary counts of workflow runs by status."""
    result = await db.execute(
        select(AgentWorkflowRun.status, func.count(AgentWorkflowRun.id))
        .group_by(AgentWorkflowRun.status)
    )
    counts = {row[0]: row[1] for row in result.all()}
    return WorkflowStatsOut(
        running=counts.get("running", 0),
        completed=counts.get("completed", 0),
        failed=counts.get("failed", 0),
        needs_review=counts.get("needs_review", 0),
        total=sum(counts.values()),
    )


@router.get("/", response_model=list[WorkflowRunOut])
async def list_workflow_runs(db: AsyncSession = Depends(get_db)):
    """List recent workflow runs (newest first, limit 50)."""
    result = await db.execute(
        select(AgentWorkflowRun)
        .order_by(AgentWorkflowRun.started_at.desc())
        .limit(50)
    )
    return [WorkflowRunOut.model_validate(r) for r in result.scalars().all()]


@router.get("/{run_id}", response_model=WorkflowRunOut)
async def get_workflow_run(run_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a single workflow run with full step detail."""
    result = await db.execute(
        select(AgentWorkflowRun).where(AgentWorkflowRun.id == run_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    return WorkflowRunOut.model_validate(run)
