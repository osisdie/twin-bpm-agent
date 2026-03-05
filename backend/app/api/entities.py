"""Entity API endpoints — the 'front door' of the TwinBPM."""

import random
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.entities import (
    Channel,
    Customer,
    DataLineage,
    Employee,
    Inventory,
    Order,
    OrderItem,
    Product,
)
from app.schemas.entities import (
    ChannelOut,
    CustomerOut,
    EmployeeOut,
    EntityGraph,
    FeatureVector,
    GraphEdge,
    GraphNode,
    InventoryOut,
    LineageOut,
    OrderOut,
    PaginatedResponse,
    ProductOut,
)

router = APIRouter(prefix="/api/v1", tags=["entities"])

# Map entity type string to SQLAlchemy model
ENTITY_MAP = {
    "product": (Product, ProductOut),
    "customer": (Customer, CustomerOut),
    "order": (Order, OrderOut),
    "channel": (Channel, ChannelOut),
    "employee": (Employee, EmployeeOut),
    "inventory": (Inventory, InventoryOut),
}


@router.get("/entities/{entity_type}")
async def list_entities(
    entity_type: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List entities with pagination and optional filtering."""
    if entity_type not in ENTITY_MAP:
        raise HTTPException(404, f"Unknown entity type: {entity_type}")

    model, schema = ENTITY_MAP[entity_type]
    query = select(model)

    if status and hasattr(model, "status"):
        query = query.where(model.status == status)

    if search and hasattr(model, "name"):
        query = query.where(model.name.ilike(f"%{search}%"))

    # Count
    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginate
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        items=[schema.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.get("/entities/{entity_type}/{entity_id}")
async def get_entity(
    entity_type: str,
    entity_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a single entity by ID."""
    if entity_type not in ENTITY_MAP:
        raise HTTPException(404, f"Unknown entity type: {entity_type}")

    model, schema = ENTITY_MAP[entity_type]
    result = await db.execute(select(model).where(model.id == entity_id))
    entity = result.scalar_one_or_none()
    if not entity:
        raise HTTPException(404, f"{entity_type} not found")
    return schema.model_validate(entity)


@router.get("/entities/{entity_type}/{entity_id}/graph", response_model=EntityGraph)
async def get_entity_graph(
    entity_type: str,
    entity_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get the entity relationship graph (1-2 hops) for visualization."""
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []

    if entity_type == "customer":
        customer = (
            await db.execute(select(Customer).where(Customer.id == entity_id))
        ).scalar_one_or_none()
        if not customer:
            raise HTTPException(404, "Customer not found")

        nodes.append(
            GraphNode(
                id=str(customer.id),
                type="customer",
                label=customer.name,
                properties={"segment": customer.segment, "region": customer.region},
            )
        )

        orders = (
            (
                await db.execute(
                    select(Order)
                    .where(Order.customer_id == entity_id)
                    .options(selectinload(Order.items).selectinload(OrderItem.product))
                )
            )
            .scalars()
            .all()
        )

        product_ids_seen = set()
        for order in orders:
            nodes.append(
                GraphNode(
                    id=str(order.id),
                    type="order",
                    label=order.order_number,
                    properties={"status": order.order_status, "amount": order.total_amount},
                )
            )
            edges.append(
                GraphEdge(source=str(customer.id), target=str(order.id), relation="places")
            )

            if order.channel_id:
                channel = (
                    await db.execute(select(Channel).where(Channel.id == order.channel_id))
                ).scalar_one_or_none()
                if channel and str(channel.id) not in [n.id for n in nodes]:
                    nodes.append(
                        GraphNode(
                            id=str(channel.id),
                            type="channel",
                            label=channel.name,
                            properties={"type": channel.channel_type},
                        )
                    )
                if channel:
                    edges.append(
                        GraphEdge(source=str(order.id), target=str(channel.id), relation="via")
                    )

            for item in order.items:
                if item.product_id not in product_ids_seen:
                    product_ids_seen.add(item.product_id)
                    nodes.append(
                        GraphNode(
                            id=str(item.product_id),
                            type="product",
                            label=item.product.name,
                            properties={"sku": item.product.sku, "price": item.product.price},
                        )
                    )
                edges.append(
                    GraphEdge(
                        source=str(order.id), target=str(item.product_id), relation="contains"
                    )
                )

    elif entity_type == "product":
        product = (
            await db.execute(select(Product).where(Product.id == entity_id))
        ).scalar_one_or_none()
        if not product:
            raise HTTPException(404, "Product not found")

        nodes.append(
            GraphNode(
                id=str(product.id),
                type="product",
                label=product.name,
                properties={"sku": product.sku, "category": product.category},
            )
        )

        # Inventory
        invs = (
            (await db.execute(select(Inventory).where(Inventory.product_id == entity_id)))
            .scalars()
            .all()
        )
        for inv in invs:
            nodes.append(
                GraphNode(
                    id=str(inv.id),
                    type="inventory",
                    label=f"{inv.warehouse}",
                    properties={"qty": inv.quantity_on_hand},
                )
            )
            edges.append(GraphEdge(source=str(inv.id), target=str(product.id), relation="stocks"))

        # Orders containing this product
        items = (
            (
                await db.execute(
                    select(OrderItem)
                    .where(OrderItem.product_id == entity_id)
                    .options(selectinload(OrderItem.order).selectinload(Order.customer))
                )
            )
            .scalars()
            .all()
        )
        order_ids_seen = set()
        for item in items[:10]:  # limit
            if item.order_id not in order_ids_seen:
                order_ids_seen.add(item.order_id)
                nodes.append(
                    GraphNode(
                        id=str(item.order.id),
                        type="order",
                        label=item.order.order_number,
                        properties={"status": item.order.order_status},
                    )
                )
                edges.append(
                    GraphEdge(
                        source=str(item.order.id), target=str(product.id), relation="contains"
                    )
                )
                if item.order.customer and str(item.order.customer.id) not in [n.id for n in nodes]:
                    nodes.append(
                        GraphNode(
                            id=str(item.order.customer.id),
                            type="customer",
                            label=item.order.customer.name,
                        )
                    )
                    edges.append(
                        GraphEdge(
                            source=str(item.order.customer.id),
                            target=str(item.order.id),
                            relation="places",
                        )
                    )
    else:
        raise HTTPException(400, f"Graph not yet supported for {entity_type}")

    return EntityGraph(nodes=nodes, edges=edges)


@router.get("/entities/{entity_type}/{entity_id}/timeline")
async def get_entity_timeline(
    entity_type: str,
    entity_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get the change timeline (lineage) for an entity."""
    result = await db.execute(
        select(DataLineage)
        .where(DataLineage.entity_type == entity_type, DataLineage.entity_id == entity_id)
        .order_by(DataLineage.timestamp.desc())
        .limit(50)
    )
    return [LineageOut.model_validate(r) for r in result.scalars().all()]


@router.get("/lineage/{entity_id}")
async def get_lineage(
    entity_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get data lineage for any entity."""
    result = await db.execute(
        select(DataLineage)
        .where(DataLineage.entity_id == entity_id)
        .order_by(DataLineage.timestamp.desc())
    )
    return [LineageOut.model_validate(r) for r in result.scalars().all()]


@router.post("/search")
async def search_entities(
    q: str = Query(..., min_length=1),
    entity_types: list[str] | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Full-text search across entity types."""
    results = {}
    types_to_search = entity_types or list(ENTITY_MAP.keys())

    for etype in types_to_search:
        if etype not in ENTITY_MAP:
            continue
        model, schema = ENTITY_MAP[etype]
        if hasattr(model, "name"):
            query = select(model).where(model.name.ilike(f"%{q}%")).limit(10)
            res = await db.execute(query)
            results[etype] = [schema.model_validate(r) for r in res.scalars().all()]

    return results


@router.get("/features/{entity_id}", response_model=FeatureVector)
async def get_feature_vector(
    entity_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Feature Store — return computed feature vector for an entity.

    Checks customer first, then product. Returns RFM features for customers
    or category/price features for products, plus an embedding placeholder.
    """
    # Try customer
    customer = (
        await db.execute(select(Customer).where(Customer.id == entity_id))
    ).scalar_one_or_none()
    if customer:
        order_count = (
            await db.execute(select(func.count(Order.id)).where(Order.customer_id == entity_id))
        ).scalar() or 0
        total_spend = (
            await db.execute(
                select(func.coalesce(func.sum(Order.total_amount), 0)).where(
                    Order.customer_id == entity_id
                )
            )
        ).scalar() or 0
        latest_order = (
            await db.execute(
                select(func.max(Order.ordered_at)).where(Order.customer_id == entity_id)
            )
        ).scalar()
        recency_days = (datetime.utcnow() - latest_order).days if latest_order else 999

        return FeatureVector(
            entity_id=entity_id,
            entity_type="customer",
            features={
                "recency_days": recency_days,
                "frequency": order_count,
                "monetary": round(float(total_spend), 2),
                "ltv": customer.ltv or 0,
                "segment": customer.segment,
                "embedding": [round(random.uniform(-1, 1), 4) for _ in range(8)],
            },
            computed_at=datetime.utcnow(),
        )

    # Try product
    product = (
        await db.execute(select(Product).where(Product.id == entity_id))
    ).scalar_one_or_none()
    if product:
        order_item_count = (
            await db.execute(
                select(func.count(OrderItem.id)).where(OrderItem.product_id == entity_id)
            )
        ).scalar() or 0
        total_qty_sold = (
            await db.execute(
                select(func.coalesce(func.sum(OrderItem.quantity), 0)).where(
                    OrderItem.product_id == entity_id
                )
            )
        ).scalar() or 0

        return FeatureVector(
            entity_id=entity_id,
            entity_type="product",
            features={
                "category": product.category,
                "price": product.price,
                "times_ordered": order_item_count,
                "total_qty_sold": int(total_qty_sold),
                "embedding": [round(random.uniform(-1, 1), 4) for _ in range(8)],
            },
            computed_at=datetime.utcnow(),
        )

    raise HTTPException(404, "Entity not found — only customer and product features are supported")
