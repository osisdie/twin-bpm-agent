"""
Agent Runner — Simulates the data pipeline agents for the TwinBPM POC.
1. Seeds the database on first run
2. Periodically runs simulated CDC/batch/entity-resolution agents
"""
import asyncio
import os
import sys
import random
import uuid
from datetime import datetime, timedelta

# Add backend to path for model reuse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import text, select, func, case, and_, or_

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://bpm:change-me@postgres:5432/twinbpm"
)


async def wait_for_db():
    """Wait until the database is ready."""
    engine = create_async_engine(DATABASE_URL, echo=False)
    for attempt in range(30):
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            print("[Agent Runner] Database is ready.")
            await engine.dispose()
            return
        except Exception:
            print(f"[Agent Runner] Waiting for database... (attempt {attempt + 1}/30)")
            await asyncio.sleep(2)
    await engine.dispose()
    raise RuntimeError("Database not available after 60 seconds")


async def run_seed():
    """Run the seed data script."""
    from data.seed.seed_data import seed
    await seed(DATABASE_URL)


async def simulate_pipeline_tick(session_maker):
    """Simulate a single pipeline tick — updates pipeline runs and modifies some data."""
    async with session_maker() as db:
        from app.models.entities import PipelineRun, Order
        from sqlalchemy import select, update

        # Mark some running pipelines as completed
        result = await db.execute(
            select(PipelineRun).where(PipelineRun.status == "running").limit(3)
        )
        for run in result.scalars().all():
            run.status = random.choice(["completed", "completed", "completed", "failed"])
            run.finished_at = datetime.utcnow()
            run.records_processed = random.randint(50, 5000)
            if run.status == "failed":
                run.records_failed = random.randint(1, 20)
                run.error_message = random.choice([
                    "Connection timeout to source system",
                    "Schema validation failed for 3 records",
                    "Rate limit exceeded on source API",
                ])

        # Start a new pipeline run
        pipeline_options = [
            ("CDC — Transaction Stream", "cdc", "ERP"),
            ("CDC — Account Sync", "cdc", "IoT Gateway"),
            ("Batch — Asset Inventory Sync", "batch", "Edge Nodes"),
            ("Entity Resolution — Account", "resolution", "Mixed"),
            ("Quality Gate — All Entities", "batch", "Internal"),
        ]
        name, ptype, source = random.choice(pipeline_options)
        new_run = PipelineRun(
            pipeline_name=name,
            pipeline_type=ptype,
            source_system=source,
            status="running",
            records_processed=0,
            records_failed=0,
        )
        db.add(new_run)

        # Simulate some order status changes (CDC-like)
        orders = (await db.execute(
            select(Order).where(Order.order_status == "confirmed").limit(2)
        )).scalars().all()
        for order in orders:
            order.order_status = "shipped"
            order.updated_at = datetime.utcnow()

        await db.commit()
        print(f"[Agent] Pipeline tick: started '{name}', updated {len(orders)} orders")


async def run_workflow_cycle(session_maker):
    """Run a LangGraph governance workflow against a random entity."""
    from workflow import workflow
    from app.models.entities import AgentWorkflowRun, Product, Customer, Order
    from sqlalchemy import select

    entity_types = [
        ("product", Product),
        ("customer", Customer),
        ("order", Order),
    ]

    async with session_maker() as db:
        # Pick a random entity type and fetch a random entity ID
        etype, model = random.choice(entity_types)
        result = await db.execute(select(model.id).limit(20))
        ids = [str(row[0]) for row in result.all()]

        if not ids:
            print(f"[Agent] No {etype} entities found, skipping workflow")
            return

        entity_id = random.choice(ids)

        # Execute the LangGraph workflow
        started_at = datetime.utcnow()
        print(f"[Agent] Starting LangGraph workflow: {etype}/{entity_id}")

        try:
            initial_state = {
                "entity_type": etype,
                "entity_id": entity_id,
                "entity_data": {},
                "quality_score": 0.0,
                "actions": [],
                "status": "running",
                "steps": [],
            }
            final_state = await workflow.ainvoke(initial_state)

            # Save the workflow run record
            run = AgentWorkflowRun(
                id=uuid.uuid4(),
                workflow_name="digital-twin-governance",
                entity_type=etype,
                entity_id=entity_id,
                status=final_state.get("status", "completed"),
                quality_score=final_state.get("quality_score"),
                actions=final_state.get("actions"),
                steps=final_state.get("steps"),
                started_at=started_at,
                finished_at=datetime.utcnow(),
                error_message=final_state.get("error"),
            )
            db.add(run)
            await db.commit()

            print(f"[Agent] Workflow completed: {etype}/{entity_id} → {final_state.get('status')} "
                  f"(quality={final_state.get('quality_score', 'N/A')}, steps={len(final_state.get('steps', []))})")

        except Exception as e:
            # Save a failed run record
            run = AgentWorkflowRun(
                id=uuid.uuid4(),
                workflow_name="digital-twin-governance",
                entity_type=etype,
                entity_id=entity_id,
                status="failed",
                started_at=started_at,
                finished_at=datetime.utcnow(),
                error_message=str(e),
                steps=[{"node": "workflow", "status": "failed", "timestamp": datetime.utcnow().isoformat(), "detail": str(e)}],
            )
            db.add(run)
            await db.commit()
            print(f"[Agent] Workflow failed: {etype}/{entity_id} → {e}")


async def run_quality_scoring(session_maker):
    """Compute real quality scores for all entity types and insert DataQualityReport rows."""
    from app.models.entities import (
        Product, Customer, Order, Channel, Employee, Inventory, DataQualityReport,
    )

    now = datetime.utcnow()
    one_hour_ago = now - timedelta(hours=1)
    one_day_ago = now - timedelta(days=1)
    seven_days_ago = now - timedelta(days=7)

    # ── Scoring definitions per entity type ──
    # Each entry: (entity_type_name, Model, nullable_columns, accuracy_conditions, timestamp_column)
    entity_configs = [
        (
            "product", Product,
            [Product.subcategory, Product.specs],
            [Product.price > 0, Product.sku != "", Product.name != ""],
            Product.updated_at,
        ),
        (
            "customer", Customer,
            [Customer.industry, Customer.email, Customer.ltv],
            [
                or_(Customer.email.is_(None), Customer.email.like("%@%")),
                or_(Customer.ltv.is_(None), Customer.ltv >= 0),
                Customer.name != "",
            ],
            Customer.updated_at,
        ),
        (
            "order", Order,
            [Order.channel_id],
            [
                Order.total_amount > 0,
                Order.order_status.in_(["pending", "confirmed", "shipped", "delivered", "cancelled"]),
                Order.ordered_at.isnot(None),
            ],
            Order.updated_at,
        ),
        (
            "channel", Channel,
            [Channel.manager_id],
            [
                Channel.code != "",
                Channel.channel_type.in_(["Distributor", "Online", "Retail", "Partner", "Direct"]),
                Channel.name != "",
            ],
            Channel.updated_at,
        ),
        (
            "employee", Employee,
            [Employee.team],
            [Employee.employee_id != "", Employee.department != "", Employee.name != ""],
            Employee.updated_at,
        ),
        (
            "inventory", Inventory,
            [],  # no nullable fields → always 100
            [
                Inventory.quantity_on_hand >= 0,
                Inventory.reorder_point >= 0,
                Inventory.quantity_in_transit >= 0,
            ],
            Inventory.updated_at,
        ),
    ]

    async with session_maker() as db:
        for entity_name, model, nullable_cols, accuracy_rules, ts_col in entity_configs:
            # ── Total record count ──
            total = (await db.execute(select(func.count()).select_from(model))).scalar() or 0
            if total == 0:
                continue

            # ── Completeness: % of nullable slots that are filled ──
            if nullable_cols:
                # SUM of non-null counts across all nullable columns / (total * num_columns) * 100
                filled_expr = sum(func.count(col) for col in nullable_cols)
                total_slots = total * len(nullable_cols)
                filled_count = (await db.execute(select(filled_expr).select_from(model))).scalar() or 0
                completeness = round(filled_count / total_slots * 100, 2)
            else:
                completeness = 100.0

            # ── Accuracy: % of records passing ALL business rules ──
            passing_expr = func.count(case((and_(*accuracy_rules), 1)))
            passing_count = (await db.execute(
                select(passing_expr).select_from(model)
            )).scalar() or 0
            accuracy = round(passing_count / total * 100, 2)

            # ── Freshness: average recency score per record ──
            freshness_case = case(
                (ts_col >= one_hour_ago, 100),
                (ts_col >= one_day_ago, 80),
                (ts_col >= seven_days_ago, 50),
                else_=20,
            )
            freshness = (await db.execute(
                select(func.avg(freshness_case)).select_from(model)
            )).scalar() or 20.0
            freshness = round(float(freshness), 2)

            # ── Issues breakdown ──
            null_fields = (total * len(nullable_cols) - (filled_count if nullable_cols else 0)) if nullable_cols else 0
            rule_violations = total - passing_count
            stale_count = (await db.execute(
                select(func.count()).select_from(model).where(ts_col < seven_days_ago)
            )).scalar() or 0

            # ── Insert report row ──
            report = DataQualityReport(
                entity_type=entity_name,
                total_records=total,
                valid_records=passing_count,
                invalid_records=total - passing_count,
                completeness_score=completeness,
                accuracy_score=accuracy,
                freshness_score=freshness,
                issues={"null_fields": null_fields, "rule_violations": rule_violations, "stale_records": stale_count},
                checked_at=now,
            )
            db.add(report)

            print(f"[Quality] {entity_name}: completeness={completeness}%, accuracy={accuracy}%, freshness={freshness}%")

        await db.commit()
        print("[Quality] Scoring cycle complete — 6 reports inserted.")


async def main():
    print("[Agent Runner] Starting TwinBPM Agent Runner...")
    await wait_for_db()

    # Run seed
    print("[Agent Runner] Running seed data...")
    await run_seed()

    # Create engine for continuous operation
    engine = create_async_engine(DATABASE_URL, echo=False, pool_size=5)
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # Continuous simulation loop: pipeline ticks + workflow cycles + quality scoring
    print("[Agent Runner] Starting pipeline simulation loop (every 30s) + workflow (every 60s) + quality scoring (every 90s)...")
    tick_count = 0
    while True:
        try:
            await simulate_pipeline_tick(session_maker)
        except Exception as e:
            print(f"[Agent] Error in pipeline tick: {e}")

        tick_count += 1

        # Run workflow every ~60s (every 2nd tick)
        if tick_count % 2 == 0:
            try:
                await run_workflow_cycle(session_maker)
            except Exception as e:
                print(f"[Agent] Error in workflow cycle: {e}")

        # Run quality scoring every ~90s (every 3rd tick)
        if tick_count % 3 == 0:
            try:
                await run_quality_scoring(session_maker)
            except Exception as e:
                print(f"[Agent] Error in quality scoring: {e}")

        await asyncio.sleep(30)


if __name__ == "__main__":
    asyncio.run(main())
