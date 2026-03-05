"""
Seed data generator for TwinBPM TwinBPM POC.
Generates realistic mock data for Products, Customers, Orders, Channels, Employees, Inventory.
Run via: python -m data.seed.seed_data  (or called from the agents container)
"""
import asyncio
import random
import uuid
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import text

# Re-use models
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))

from app.core.database import Base
from app.models.entities import (
    Product, Customer, Order, OrderItem, Channel, Employee, Inventory,
    DataLineage, DataQualityReport, PipelineRun,
    BronzeRecord, SilverRecord, QuarantineRecord, channel_products,
)

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://bpm:change-me@postgres:5432/twinbpm"
)

# ── Constants ──
REGIONS = ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East"]
COUNTRIES = {
    "North America": ["United States", "Canada", "Mexico"],
    "Europe": ["Germany", "France", "United Kingdom", "Netherlands", "Sweden"],
    "Asia Pacific": ["Japan", "Singapore", "Australia", "South Korea", "Taiwan"],
    "Latin America": ["Brazil", "Argentina", "Colombia"],
    "Middle East": ["UAE", "Saudi Arabia", "Israel"],
}
SEGMENTS = ["Enterprise", "SMB", "Startup", "Government"]
INDUSTRIES = ["Technology", "Manufacturing", "Healthcare", "Finance", "Retail", "Energy"]
DEPARTMENTS = ["Sales", "Engineering", "Marketing", "Operations", "Finance", "HR", "Product"]
CHANNEL_TYPES = ["Distributor", "Online", "Retail", "Partner", "Direct"]

PRODUCT_CATEGORIES = {
    "Device": ["Interactive Display", "Edge Gateway", "Sensor Hub", "Digital Signage"],
    "Asset": ["Deployment Kit", "Maintenance Module", "Monitoring Agent"],
    "Component": ["Power Supply", "Display Panel", "Network Card", "Firmware Image"],
}


async def seed(db_url: str = DATABASE_URL):
    engine = create_async_engine(db_url, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_maker() as db:
        # Check if already seeded
        result = await db.execute(text("SELECT count(*) FROM products"))
        count = result.scalar()
        if count and count > 0:
            print(f"Database already seeded ({count} products). Skipping.")
            await engine.dispose()
            return

        print("Seeding TwinBPM database...")

        # ── Employees ──
        employees = []
        for i in range(25):
            dept = random.choice(DEPARTMENTS)
            emp = Employee(
                employee_id=f"EMP-{1000 + i}",
                name=random.choice(["Alice", "Bob", "Carol", "David", "Elena", "Frank", "Grace", "Henry", "Ivy", "Jack"]) + " " +
                     random.choice(["Chen", "Smith", "Garcia", "Mueller", "Tanaka", "Kim", "Johansson", "Patel", "Santos", "Cohen"]),
                department=dept,
                role=random.choice(["Manager", "Senior Engineer", "Director", "VP", "Analyst", "Lead", "Coordinator"]),
                team=f"{dept} Team {random.randint(1, 3)}",
                source_system="HRIS",
            )
            employees.append(emp)
            db.add(emp)

        await db.flush()
        print(f"  Created {len(employees)} employees")

        # ── Channels ──
        channels = []
        for i, ctype in enumerate(CHANNEL_TYPES):
            for region in REGIONS:
                ch = Channel(
                    code=f"CH-{ctype[:3].upper()}-{region[:2].upper()}-{i:02d}",
                    name=f"{ctype} — {region}",
                    channel_type=ctype,
                    region=region,
                    manager_id=random.choice(employees).id,
                    source_system="CRM",
                )
                channels.append(ch)
                db.add(ch)

        await db.flush()
        print(f"  Created {len(channels)} channels")

        # ── Products ──
        products = []
        for cat, items in PRODUCT_CATEGORIES.items():
            for item_name in items:
                prod = Product(
                    sku=f"SKU-{cat[:3].upper()}-{item_name.replace(' ', '')[:6].upper()}-{random.randint(100, 999)}",
                    name=f"DT-{item_name}",
                    category=cat,
                    subcategory=item_name,
                    price=round(random.uniform(99, 25000), 2),
                    specs={"version": f"v{random.randint(1, 5)}.{random.randint(0, 9)}", "tier": random.choice(["Basic", "Pro", "Enterprise"])},
                    source_system="ERP",
                )
                products.append(prod)
                db.add(prod)

        await db.flush()
        print(f"  Created {len(products)} products")

        # ── Customers ──
        customers = []
        company_names = [
            "Nexus Corp", "Apex Industries", "Quantum Dynamics", "Stellar Solutions",
            "Orion Tech", "Atlas Systems", "Zenith Global", "Vanguard Inc",
            "Pinnacle Digital", "Horizon Enterprises", "Catalyst Labs", "Nova Partners",
            "Summit Group", "Vertex Analytics", "Prism Networks", "Eclipse Software",
            "Meridian Corp", "Ascend Consulting", "Forge Manufacturing", "Pulse Energy",
            "Beacon Healthcare", "Riviera Finance", "Aurora Retail", "Titan Logistics",
            "Sapphire Media", "Cobalt Defense", "Ivory Education", "Ember Hospitality",
            "Jade Agriculture", "Crimson Sports",
        ]
        for i, company in enumerate(company_names):
            region = random.choice(REGIONS)
            cust = Customer(
                account_id=f"ACC-{10000 + i}",
                name=company,
                segment=random.choice(SEGMENTS),
                region=region,
                country=random.choice(COUNTRIES[region]),
                industry=random.choice(INDUSTRIES),
                email=f"contact@{company.lower().replace(' ', '')}.com",
                source_system=random.choice(["CRM", "ERP"]),
                ltv=round(random.uniform(5000, 500000), 2),
            )
            customers.append(cust)
            db.add(cust)

        await db.flush()
        print(f"  Created {len(customers)} customers")

        # ── Orders ──
        orders = []
        statuses = ["pending", "confirmed", "shipped", "delivered", "cancelled"]
        for i in range(120):
            customer = random.choice(customers)
            channel = random.choice(channels)
            num_items = random.randint(1, 4)
            order_products = random.sample(products, min(num_items, len(products)))
            total = 0
            ordered_at = datetime.utcnow() - timedelta(days=random.randint(0, 365))

            order = Order(
                order_number=f"ORD-{2024000 + i}",
                customer_id=customer.id,
                channel_id=channel.id,
                total_amount=0,
                currency=random.choice(["USD", "EUR", "JPY"]),
                order_status=random.choice(statuses),
                source_system="ERP",
                ordered_at=ordered_at,
            )
            db.add(order)
            await db.flush()

            for prod in order_products:
                qty = random.randint(1, 10)
                price = prod.price * (1 - random.uniform(0, 0.15))  # possible discount
                item = OrderItem(
                    order_id=order.id,
                    product_id=prod.id,
                    quantity=qty,
                    unit_price=round(price, 2),
                )
                total += qty * round(price, 2)
                db.add(item)

            order.total_amount = round(total, 2)
            orders.append(order)

        await db.flush()
        print(f"  Created {len(orders)} orders")

        # ── Inventory ──
        warehouses = ["WH-US-East", "WH-US-West", "WH-EU-Central", "WH-APAC-Tokyo", "WH-LATAM-Sao"]
        for prod in products:
            for wh in random.sample(warehouses, random.randint(2, 4)):
                region = wh.split("-")[1]
                region_map = {"US": "North America", "EU": "Europe", "APAC": "Asia Pacific", "LATAM": "Latin America"}
                inv = Inventory(
                    product_id=prod.id,
                    warehouse=wh,
                    region=region_map.get(region, "North America"),
                    quantity_on_hand=random.randint(0, 5000),
                    quantity_in_transit=random.randint(0, 500),
                    reorder_point=random.randint(50, 500),
                    source_system="ERP",
                )
                db.add(inv)

        await db.flush()
        print("  Created inventory records")

        # ── Data Lineage ──
        entity_types = ["product", "customer", "order"]
        layers = ["bronze", "silver", "gold"]
        operations = ["ingest", "clean", "deduplicate", "validate", "merge", "resolve", "publish"]
        for _ in range(200):
            etype = random.choice(entity_types)
            if etype == "product":
                eid = random.choice(products).id
            elif etype == "customer":
                eid = random.choice(customers).id
            else:
                eid = random.choice(orders).id

            lineage = DataLineage(
                entity_type=etype,
                entity_id=eid,
                source_system=random.choice(["ERP", "CMDB", "IoT Gateway"]),
                layer=random.choice(layers),
                operation=random.choice(operations),
                details={"records": random.randint(1, 100), "duration_ms": random.randint(10, 5000)},
                timestamp=datetime.utcnow() - timedelta(hours=random.randint(0, 720)),
            )
            db.add(lineage)

        # ── Data Quality Reports ──
        for etype in ["product", "customer", "order", "channel", "employee", "inventory"]:
            for days_ago in range(7):
                total = random.randint(50, 500)
                valid = int(total * random.uniform(0.85, 0.99))
                dq = DataQualityReport(
                    entity_type=etype,
                    total_records=total,
                    valid_records=valid,
                    invalid_records=total - valid,
                    completeness_score=round(random.uniform(80, 99), 1),
                    accuracy_score=round(random.uniform(85, 99), 1),
                    freshness_score=round(random.uniform(70, 99), 1),
                    issues={"null_fields": random.randint(0, 10), "duplicates": random.randint(0, 5)} if random.random() > 0.5 else None,
                    checked_at=datetime.utcnow() - timedelta(days=days_ago),
                )
                db.add(dq)

        # ── Pipeline Runs ──
        pipeline_names = [
            ("CDC — Transaction Stream", "cdc", "ERP"),
            ("CDC — Device Registry", "cdc", "CMDB"),
            ("CDC — Account Sync", "cdc", "IoT Gateway"),
            ("Batch — Asset Inventory Sync", "batch", "Edge Nodes"),
            ("Entity Resolution — Account", "resolution", "Mixed"),
            ("Entity Resolution — Device", "resolution", "Mixed"),
            ("Quality Gate — All Entities", "batch", "Internal"),
        ]
        for name, ptype, source in pipeline_names:
            for hours_ago in range(0, 48, random.randint(2, 8)):
                status = random.choice(["completed", "completed", "completed", "failed"]) if hours_ago > 0 else "running"
                started = datetime.utcnow() - timedelta(hours=hours_ago)
                finished = started + timedelta(minutes=random.randint(1, 30)) if status != "running" else None
                run = PipelineRun(
                    pipeline_name=name,
                    pipeline_type=ptype,
                    source_system=source,
                    status=status,
                    records_processed=random.randint(100, 10000) if status == "completed" else 0,
                    records_failed=random.randint(0, 50) if status == "failed" else 0,
                    started_at=started,
                    finished_at=finished,
                    error_message="Connection timeout to source system" if status == "failed" else None,
                )
                db.add(run)

        # ── Channel → Product assignments ──
        for ch in channels:
            assigned = random.sample(products, random.randint(2, min(6, len(products))))
            for prod in assigned:
                await db.execute(
                    channel_products.insert().values(channel_id=ch.id, product_id=prod.id)
                )
        print("  Created channel-product associations")

        # ── Bronze Records ──
        bronze_records = []
        source_systems = ["ERP", "CMDB", "IoT Gateway", "Edge Nodes"]
        for i in range(80):
            etype = random.choice(["product", "customer", "order", "employee"])
            br = BronzeRecord(
                source_system=random.choice(source_systems),
                entity_type=etype,
                raw_payload={
                    "id": f"SRC-{random.randint(10000, 99999)}",
                    "name": f"Raw {etype} record {i}",
                    "data": {"field_a": random.randint(1, 100), "field_b": f"val_{i}"},
                },
                ingestion_id=f"ING-{datetime.utcnow().strftime('%Y%m%d')}-{i:04d}",
                ingested_at=datetime.utcnow() - timedelta(hours=random.randint(0, 168)),
            )
            bronze_records.append(br)
            db.add(br)
        await db.flush()
        print(f"  Created {len(bronze_records)} bronze records")

        # ── Silver Records ──
        for br in bronze_records:
            status = random.choice(["valid", "valid", "valid", "warning"])
            gold_id = None
            if status == "valid" and br.entity_type == "product" and products:
                gold_id = random.choice(products).id
            elif status == "valid" and br.entity_type == "customer" and customers:
                gold_id = random.choice(customers).id

            sr = SilverRecord(
                bronze_id=br.id,
                entity_type=br.entity_type,
                cleaned_payload={
                    **br.raw_payload,
                    "_cleaned": True,
                    "_normalized_name": br.raw_payload.get("name", "").upper(),
                },
                validation_status=status,
                gold_entity_id=gold_id,
                processed_at=br.ingested_at + timedelta(minutes=random.randint(1, 30)),
            )
            db.add(sr)
        print(f"  Created {len(bronze_records)} silver records")

        # ── Quarantine Records ──
        failure_reasons = [
            "Missing required field: email",
            "Duplicate record detected (account_id collision)",
            "Invalid currency code: XYZ",
            "Price value negative: -45.00",
            "Schema validation failed: unexpected field 'legacy_code'",
            "Referential integrity: channel_id not found",
            "Data type mismatch: expected integer for quantity",
            "Encoding error: invalid UTF-8 sequence",
        ]
        for i in range(25):
            qr = QuarantineRecord(
                source_system=random.choice(source_systems),
                entity_type=random.choice(["product", "customer", "order"]),
                raw_payload={
                    "bad_record_id": f"QR-{random.randint(1000, 9999)}",
                    "partial_data": {"name": f"Bad Record {i}"},
                },
                failure_reason=random.choice(failure_reasons),
                severity=random.choice(["warning", "error", "error", "critical"]),
                quarantined_at=datetime.utcnow() - timedelta(hours=random.randint(0, 336)),
            )
            db.add(qr)
        print("  Created 25 quarantine records")

        await db.commit()
        print("Seed data complete!")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
