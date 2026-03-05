# TwinBPM Platform

A **governable, observable, and AI-ready** TwinBPM data platform that unifies enterprise entities across heterogeneous source systems into a single source of truth. Built on a **Medallion Architecture** (Bronze → Silver → Gold) with quality gates, quarantine isolation, data lineage tracking, and pipeline observability — designed for enterprises that need **auditable, controllable** data at global scale.

> **Open source under MIT License** — contributions, ideas, and feedback are warmly welcome!

---

## Design Principles

| Principle | How This POC Demonstrates It |
|---|---|
| **Single Source of Truth** | Gold Layer entities are the canonical, deduplicated representation of all upstream data |
| **Governable Data Pipeline** | Every record passes through Bronze → Silver quality gates; failed records are quarantined with failure reasons, not silently dropped |
| **Full Lineage & Auditability** | `data_lineage` table tracks every transformation (ingest → deduplicate → resolve) with source system, layer, and timestamp |
| **Observable Everything** | Pipeline runs are tracked in real-time; health checks verify all dependencies (PG, Redis, pipelines); Prometheus + Grafana for metrics |
| **AI-Ready Feature Serving** | Feature Store computes entity vectors (RFM for customers, category/price for products) on demand for downstream ML/AI consumption |
| **Knowledge Graph Relationships** | Entity graph traversal (1–2 hops) reveals cross-entity connections — orders → customers → channels → products |
| **Human-in-the-Loop Ready** | Architecture supports HITL approval gates for critical agent decisions (designed for LangGraph integration) |

---

## Architecture

```mermaid
flowchart TB
    subgraph Sources["Source Systems"]
        direction LR
        ERP["ERP"]
        CRM["CRM"]
        IoT["IoT / Sensors"]
        SaaS["SaaS Platforms"]
    end

    subgraph Medallion["Medallion Architecture — Governance Pipeline"]
        direction TB
        Bronze["Bronze Layer<br>(Raw Ingestion)<br>Immutable audit trail"]
        Silver["Silver Layer<br>(Validated / Cleaned)<br>Schema + completeness gates"]
        Gold["Gold Layer<br>(Canonical Entity Models)<br>Single source of truth"]
        Q["Quarantine<br>(Failed Records)<br>Failure reason + severity"]
    end

    subgraph Platform["TwinBPM Platform"]
        direction TB
        API["Entity API<br>/api/v1"]
        FS["Feature Store<br>AI-ready vectors"]
        DQ["Data Quality<br>Scores + reports"]
        Cat["Data Catalog<br>Metadata search"]
        Lin["Data Lineage<br>Full audit trail"]
    end

    subgraph Agent["Agent Workflow Layer (Future)"]
        direction LR
        Retrieve["Retrieve<br>Entity State"]
        Analyze["Analyze<br>& Decide"]
        Act["Generate<br>& Act"]
        HITL["HITL<br>Checkpoint"]
    end

    subgraph Observe["Observability"]
        direction LR
        Dash["Dashboard<br>Real-time overview"]
        Pipe["Pipeline Monitor<br>Run status + errors"]
        Prom["Prometheus<br>Metrics"]
        Graf["Grafana<br>Alerts"]
    end

    Sources --> Bronze
    Bronze --> Silver
    Silver --> Gold
    Silver -.->|"failed validation"| Q
    Gold --> API
    API --> FS
    API --> DQ
    API --> Cat
    API --> Lin
    API --> Agent
    Retrieve --> Analyze --> Act --> HITL
    HITL -.->|"approved"| Gold
    API --> Observe
```

---

## Agent Workflow Blueprint

The TwinBPM is not a passive data store — it is designed to support **autonomous agent workflows** that read entity state, analyze, decide, and act, with human oversight at critical checkpoints.

```mermaid
stateDiagram-v2
    [*] --> Trigger

    state "Trigger" as Trigger {
        [*] --> EventDriven: Sensor / IoT event
        [*] --> Scheduled: Scheduled sync
        [*] --> Manual: Manual request
    }

    Trigger --> RetrieveState: Start workflow

    state "Retrieve Entity State" as RetrieveState
    note right of RetrieveState
        Read from Gold Layer
        (Single Source of Truth)
        via Entity API
    end note

    RetrieveState --> Analyze

    state "Analyze & Decide" as Analyze
    note right of Analyze
        LLM + tools compute
        health indicators,
        anomaly detection,
        feature vectors
    end note

    Analyze --> NeedsAction: Conditional edge

    state NeedsAction <<choice>>
    NeedsAction --> Generate: Action needed
    NeedsAction --> Notify: No action needed

    state "Generate & Act" as Generate
    note right of Generate
        AI content generation,
        predictive maintenance,
        automated recommendations
    end note

    Generate --> UpdateTwin

    state "Update TwinBPM" as UpdateTwin
    note right of UpdateTwin
        Write back to Gold Layer
        with full lineage trail
    end note

    UpdateTwin --> HITLGate

    state "HITL Checkpoint" as HITLGate
    note right of HITLGate
        Human reviews critical
        decisions before
        downstream propagation
    end note

    HITLGate --> Approved: Approved
    HITLGate --> Rejected: Rejected

    state Approved <<choice>>
    Approved --> PropagateDownstream
    Rejected --> RetrieveState: Retry with feedback

    state "Propagate Downstream" as PropagateDownstream
    PropagateDownstream --> Monitor

    state "Monitor & Loop" as Monitor
    Monitor --> RetrieveState: Continuous

    Notify --> Monitor
```

**Framework**: [LangGraph](https://langchain-ai.github.io/langgraph/) — its StateGraph model maps naturally to TwinBPM's "continuous sync + conditional loops" pattern, with native checkpointing, persistence, and HITL breakpoints. The `agents/workflow.py` module implements this as a running StateGraph with 5 nodes and conditional routing based on quality score thresholds.

---

## Unified Entity Model

### POC Scope (Implemented)

Six entity types demonstrate the core TwinBPM knowledge graph:

| Entity     | Table        | Key Fields                        | Relationships              |
|------------|--------------|-----------------------------------|----------------------------|
| Product    | `products`   | sku, name, category, price        | → OrderItems, Inventory, Channels |
| Customer   | `customers`  | account_id, segment, region, LTV  | → Orders                   |
| Order      | `orders`     | order_number, status, amount      | → Customer, Channel, Items |
| Channel    | `channels`   | code, type, region                | → Orders, Products, Manager |
| Employee   | `employees`  | employee_id, dept, role           | → Channels (as manager)    |
| Inventory  | `inventories`| warehouse, qty_on_hand            | → Product                  |

### Expansion Roadmap (Production)

For a full enterprise TwinBPM, the entity model extends to cover devices, content, interactions, and locations:

| Priority | Entity Type | TwinBPM Role |
|----------|-------------|-------------------|
| P0 | **Product / Device** | Physical assets — hardware, firmware versions, certifications, specifications |
| P0 | **Customer / Account** | Organizations, institutions, end users (B2B hierarchy) |
| P0 | **Asset / Installed Base** | Deployed devices — serial number, location, warranty, maintenance history |
| P1 | **User / Role** | Platform users with roles, preferences, behavioral profiles |
| P1 | **Content / Session** | Generated content, interactive sessions, AI outputs, recordings |
| P1 | **Subscription / License** | SaaS entitlements, cloud storage quotas, feature access |
| P2 | **Location / Site** | Physical spaces — rooms, buildings, regions (multi-timezone, multi-language) |
| P2 | **Partner / Channel** | Distributors, technology partners, OEM relationships |
| P2 | **Event / Interaction** | Usage events, sensor data, engagement metrics, AI tool invocations |
| P3 | **AI Feature Instance** | Specific AI tool configurations and usage (predictive models, generators) |
| P3 | **Analytics Insight** | AI-generated insights as first-class entities — recommendations, predictions |

### Governance Tables (Implemented)

| Table | Purpose |
|-------|---------|
| `bronze_records` | Raw ingestion — immutable audit trail of every source record |
| `silver_records` | Validated & cleaned — linked back to bronze for traceability |
| `quarantine_records` | Failed validation — stored with failure reason and severity for review |
| `data_lineage` | Full transformation trail — source, operation, layer, timestamp |
| `data_quality_reports` | Per-entity quality scores — completeness, accuracy, freshness |
| `pipeline_runs` | Pipeline execution history — status, record counts, error messages |

---

## Screenshots

### Governance Dashboard
Real-time platform overview: entity counts across Gold Layer, pipeline health, data quality scores, and entity distribution — a single pane of glass for TwinBPM governance.

![Dashboard](docs/screenshots/dashboard.png)

### Entity Explorer — Gold Layer Browser
Browse the canonical Gold Layer entities with type filtering, search, and pagination. Each row represents a governed, deduplicated entity.

![Entity List](docs/screenshots/entities.png)

### Knowledge Graph & Lineage
Drill into any entity to see its **relationship graph** (1–2 hop traversal across orders, channels, products) and **change timeline** (full lineage trail showing every transformation from ingestion to resolution).

![Entity Detail](docs/screenshots/entity-detail.png)

### Data Quality Gates
Quality scores (completeness, accuracy, freshness) per entity type. The **quarantine counter** shows how many records failed validation and were isolated for review — nothing is silently dropped.

![Data Quality](docs/screenshots/data-quality.png)

### Pipeline Observability
Live monitoring of all data pipelines — CDC streams, batch syncs, entity resolution, quality checks. Failed runs show error details. Running pipelines show real-time progress.

![Pipelines](docs/screenshots/pipelines.png)

### Agent Workflow Monitoring
LangGraph StateGraph execution monitoring — each workflow retrieves entity state from the Gold Layer, analyzes quality, generates corrective actions, and applies updates. Low-quality entities are routed to HITL (Human-in-the-Loop) review. The visualization shows conditional routing based on quality score thresholds.

![Agent Workflow Monitoring](docs/screenshots/agent-workflow.png)

### Agent Workflow — Execution Detail
Expanded view of a workflow run showing the per-node execution graph (with color-coded status), step-by-step timeline with timestamps and detail messages, and generated actions with priority levels.

![Agent Workflow Detail](docs/screenshots/agent-workflow-detail.png)

### Cross-Entity Search
Full-text search across all entity types in the unified Gold Layer — demonstrating that the TwinBPM is queryable as a single knowledge graph, not siloed by source system.

![Search](docs/screenshots/search.png)

### API-First Design (OpenAPI)
All governance, entity, and monitoring capabilities are exposed as structured APIs — enabling programmatic access for Agent workflows, external integrations, and CI/CD pipelines.

![API Docs](docs/screenshots/api-docs.png)

---

## Tech Stack

| Layer       | Technology                          | Role |
|-------------|-------------------------------------|------|
| Frontend    | React 19, Vite 6, TailwindCSS, Recharts | Governance dashboard & entity explorer |
| Backend     | FastAPI, SQLAlchemy 2.0 (async), Pydantic v2 | Entity API, quality gates, feature store |
| Database    | PostgreSQL 16                       | Gold Layer entities + governance tables |
| Cache       | Redis 7                             | Session cache, real-time state |
| Agents      | Python async pipeline simulator     | CDC / batch / entity resolution simulation |
| Monitoring  | Prometheus + Grafana                | Metrics collection + alerting |
| Agent WF    | LangGraph (planned)                 | StateGraph with HITL + checkpointing |
| CI/CD       | GitHub Actions                      | Lint + test + docker build |

## Quick Start

```bash
# 1. Clone and enter the project
git clone <repo-url> && cd ai-twin-digital

# 2. Setup (creates .env, builds images, seeds data)
make setup

# 3. Open the governance dashboard
open http://localhost:4873
```

Or manually:

```bash
cp .env.example .env          # Configure environment
docker compose build           # Build all images
docker compose up -d           # Start services
# Wait ~10s for DB to be ready, then seed:
docker compose exec agents python -m data.seed.seed_data
```

## API Endpoints

| Method | Endpoint                                    | Category | Description                    |
|--------|---------------------------------------------|----------|--------------------------------|
| GET    | `/api/v1/health`                            | Observability | Health check (PG + Redis + pipelines) |
| GET    | `/api/v1/dashboard/stats`                   | Governance | Aggregate platform statistics  |
| GET    | `/api/v1/entities/{type}`                   | Entity | List entities with pagination  |
| GET    | `/api/v1/entities/{type}/{id}`              | Entity | Get single entity              |
| GET    | `/api/v1/entities/{type}/{id}/graph`        | Knowledge Graph | Entity relationship graph (1-2 hops) |
| GET    | `/api/v1/entities/{type}/{id}/timeline`     | Lineage | Entity change timeline         |
| GET    | `/api/v1/features/{entity_id}`              | AI / ML | Feature Store vector           |
| GET    | `/api/v1/lineage/{entity_id}`               | Lineage | Data lineage audit trail       |
| POST   | `/api/v1/search?q=`                         | Search | Full-text entity search        |
| GET    | `/api/v1/catalog/search?q=`                 | Catalog | Data catalog metadata search   |
| GET    | `/api/v1/quality/report`                    | Quality | Data quality + quarantine      |
| GET    | `/api/v1/pipelines`                         | Observability | Pipeline run history           |
| GET    | `/docs`                                     | Docs | Swagger UI                     |
| GET    | `/metrics`                                  | Observability | Prometheus metrics             |

## Port Mapping

| Service     | Container Port | Host Port | URL                          |
|-------------|---------------|-----------|-------------------------------|
| Frontend    | 5173          | **4873**  | http://localhost:4873         |
| Backend API | 8000          | **8873**  | http://localhost:8873         |
| PostgreSQL  | 5432          | **5873**  | `localhost:5873`              |
| Redis       | 6379          | **6873**  | `localhost:6873`              |
| Prometheus  | 9090          | **9873**  | http://localhost:9873         |
| Grafana     | 3000          | **3873**  | http://localhost:3873         |

## Project Structure

```
ai-twin-digital/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── api/                # Route handlers
│   │   │   ├── dashboard.py    #   Stats, quality, pipelines, catalog
│   │   │   ├── entities.py     #   CRUD, graph, timeline, features
│   │   │   └── health.py       #   Health check (PG + Redis)
│   │   ├── core/               # Config, DB engine
│   │   ├── models/             # SQLAlchemy models (Gold + Medallion)
│   │   ├── schemas/            # Pydantic response schemas
│   │   ├── services/           # Business logic (future)
│   │   └── main.py             # App entry + lifespan
│   ├── tests/                  # pytest suite
│   ├── pyproject.toml          # Tool config (ruff, pytest)
│   ├── requirements.txt        # Python dependencies
│   └── Dockerfile
├── frontend/                   # React + Vite frontend
│   ├── src/
│   │   ├── pages/              # Dashboard, Entities, Quality, etc.
│   │   ├── lib/api.js          # API client
│   │   └── App.jsx             # Router + layout
│   ├── package.json
│   └── Dockerfile
├── agents/                     # Pipeline simulation agent
│   ├── agent_runner.py         # Async pipeline runner
│   └── Dockerfile
├── data/seed/                  # Database seed script
├── monitor/                    # Prometheus + Grafana config
│   ├── prometheus/
│   └── grafana/provisioning/
├── docker-compose.yml          # 7-service orchestration
├── Makefile                    # Dev commands
├── .env.example                # Environment template
├── .pre-commit-config.yaml     # Pre-commit hooks
└── .github/workflows/ci.yml   # GitHub Actions CI
```

## Development Commands

```bash
make help       # Show all available commands
make setup      # First-time setup (build + seed)
make dev        # Start all services
make down       # Stop all services
make build      # Rebuild Docker images
make test       # Run backend tests (pytest)
make lint       # Run ruff linter
make format     # Auto-format backend code
make seed       # Re-seed the database
make logs       # Tail all service logs
make clean      # Stop services + remove volumes
```

## Monitoring

- **Grafana Dashboard**: http://localhost:3873 (admin / admin)
- **Prometheus**: http://localhost:9873
- **API Docs (Swagger)**: http://localhost:8873/docs

## Contributing

We welcome contributions of all kinds — bug fixes, new features, documentation improvements, or even just ideas!

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-idea`)
3. Make your changes and add tests
4. Run `make lint && make test` to verify
5. Commit (`git commit -m 'Add amazing idea'`)
6. Push and open a Pull Request

Feel free to open an [Issue](../../issues) to discuss ideas before implementation.

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
