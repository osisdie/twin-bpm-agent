"""Pydantic schemas for API request/response serialization."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


# ── Product ──
class ProductOut(BaseModel):
    id: UUID
    sku: str
    name: str
    category: str
    subcategory: str | None = None
    price: float
    specs: dict | None = None
    source_system: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Customer ──
class CustomerOut(BaseModel):
    id: UUID
    account_id: str
    name: str
    segment: str
    region: str
    country: str
    industry: str | None = None
    email: str | None = None
    source_system: str
    ltv: float | None = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Channel ──
class ChannelOut(BaseModel):
    id: UUID
    code: str
    name: str
    channel_type: str
    region: str
    source_system: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Employee ──
class EmployeeOut(BaseModel):
    id: UUID
    employee_id: str
    name: str
    department: str
    role: str
    team: str | None = None
    source_system: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Order ──
class OrderItemOut(BaseModel):
    id: UUID
    product_id: UUID
    quantity: int
    unit_price: float

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: UUID
    order_number: str
    customer_id: UUID
    channel_id: UUID | None = None
    total_amount: float
    currency: str
    order_status: str
    source_system: str
    ordered_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrderDetailOut(OrderOut):
    items: list[OrderItemOut] = []


# ── Inventory ──
class InventoryOut(BaseModel):
    id: UUID
    product_id: UUID
    warehouse: str
    region: str
    quantity_on_hand: int
    quantity_in_transit: int
    reorder_point: int
    source_system: str
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Entity Graph Node ──
class GraphNode(BaseModel):
    id: str
    type: str
    label: str
    properties: dict = {}


class GraphEdge(BaseModel):
    source: str
    target: str
    relation: str


class EntityGraph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


# ── Data Lineage ──
class LineageOut(BaseModel):
    id: UUID
    entity_type: str
    entity_id: UUID
    source_system: str
    layer: str
    operation: str
    details: dict | None = None
    timestamp: datetime

    model_config = {"from_attributes": True}


# ── Data Quality ──
class DataQualityOut(BaseModel):
    id: UUID
    entity_type: str
    total_records: int
    valid_records: int
    invalid_records: int
    completeness_score: float
    accuracy_score: float
    freshness_score: float
    issues: dict | None = None
    checked_at: datetime

    model_config = {"from_attributes": True}


# ── Pipeline ──
class PipelineRunOut(BaseModel):
    id: UUID
    pipeline_name: str
    pipeline_type: str
    source_system: str
    status: str
    records_processed: int
    records_failed: int
    started_at: datetime
    finished_at: datetime | None = None
    error_message: str | None = None

    model_config = {"from_attributes": True}


# ── Dashboard ──
class DashboardStats(BaseModel):
    total_products: int
    total_customers: int
    total_orders: int
    total_channels: int
    total_employees: int
    total_inventory_items: int
    total_revenue: float
    avg_quality_score: float
    active_pipelines: int
    recent_pipeline_runs: list[PipelineRunOut]
    quality_by_entity: list[DataQualityOut]


# ── Bronze Record ──
class BronzeRecordOut(BaseModel):
    id: UUID
    source_system: str
    entity_type: str
    raw_payload: dict
    ingestion_id: str
    ingested_at: datetime

    model_config = {"from_attributes": True}


# ── Silver Record ──
class SilverRecordOut(BaseModel):
    id: UUID
    bronze_id: UUID
    entity_type: str
    cleaned_payload: dict
    validation_status: str
    gold_entity_id: UUID | None = None
    processed_at: datetime

    model_config = {"from_attributes": True}


# ── Quarantine Record ──
class QuarantineRecordOut(BaseModel):
    id: UUID
    source_system: str
    entity_type: str
    raw_payload: dict
    failure_reason: str
    severity: str
    quarantined_at: datetime

    model_config = {"from_attributes": True}


# ── Feature Store ──
class FeatureVector(BaseModel):
    entity_id: UUID
    entity_type: str
    features: dict
    computed_at: datetime


# ── Catalog Search ──
class CatalogEntry(BaseModel):
    entity_type: str
    record_count: int
    source_systems: list[str]
    freshness: str
    owner: str


# ── Agent Workflow ──
class WorkflowStepOut(BaseModel):
    node: str
    status: str
    timestamp: str
    detail: str | None = None


class WorkflowRunOut(BaseModel):
    id: UUID
    workflow_name: str
    entity_type: str
    entity_id: str
    status: str
    quality_score: float | None = None
    actions: dict | list | None = None
    steps: list[WorkflowStepOut] | None = None
    started_at: datetime
    finished_at: datetime | None = None
    error_message: str | None = None

    model_config = {"from_attributes": True}


class WorkflowStatsOut(BaseModel):
    running: int
    completed: int
    failed: int
    needs_review: int
    total: int


# ── Paginated response ──
class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
    pages: int
