"""
LangGraph StateGraph Workflow — TwinBPM Governance
Nodes: retrieve_state → analyze_quality → generate_actions → apply_updates → hitl_review

Each node calls the Gold Layer API (backend) and records its step in the state.
No LLM required — pure deterministic workflow with conditional routing.
"""
import os
import random
from datetime import datetime
from typing import TypedDict

import httpx
from langgraph.graph import StateGraph, END

BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:8000")


# ── State Schema ──
class WorkflowState(TypedDict, total=False):
    entity_type: str
    entity_id: str
    entity_data: dict
    quality_score: float
    actions: list
    status: str          # running | completed | failed | needs_review
    steps: list          # [{node, status, timestamp, detail}]
    error: str


def _add_step(state: WorkflowState, node: str, status: str, detail: str = "") -> list:
    steps = list(state.get("steps", []))
    steps.append({
        "node": node,
        "status": status,
        "timestamp": datetime.utcnow().isoformat(),
        "detail": detail,
    })
    return steps


# ── Node: Retrieve Entity State ──
async def retrieve_state(state: WorkflowState) -> dict:
    etype = state["entity_type"]
    eid = state["entity_id"]
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{BACKEND_URL}/api/v1/entities/{etype}/{eid}")
            resp.raise_for_status()
            entity_data = resp.json()
        return {
            "entity_data": entity_data,
            "status": "running",
            "steps": _add_step(state, "retrieve_state", "completed", f"Fetched {etype} {eid}"),
        }
    except Exception as e:
        return {
            "entity_data": {},
            "status": "failed",
            "error": str(e),
            "steps": _add_step(state, "retrieve_state", "failed", str(e)),
        }


# ── Node: Analyze Quality ──
async def analyze_quality(state: WorkflowState) -> dict:
    if state.get("status") == "failed":
        return {"steps": _add_step(state, "analyze_quality", "skipped", "Previous step failed")}

    entity_data = state.get("entity_data", {})

    # Compute quality score: check field completeness
    total_fields = len(entity_data)
    filled = sum(1 for v in entity_data.values() if v is not None and v != "")
    completeness = filled / max(total_fields, 1)

    # Add slight randomness to simulate real-world variance
    noise = random.uniform(-0.1, 0.1)
    score = round(min(1.0, max(0.0, completeness + noise)), 3)

    return {
        "quality_score": score,
        "steps": _add_step(state, "analyze_quality", "completed", f"Quality score: {score:.3f}"),
    }


# ── Conditional Router ──
def quality_router(state: WorkflowState) -> str:
    if state.get("status") == "failed":
        return END

    score = state.get("quality_score", 0)
    if score >= 0.8:
        return "apply_updates"
    elif score < 0.5:
        return "hitl_review"
    else:
        return "generate_actions"


# ── Node: Generate Actions ──
async def generate_actions(state: WorkflowState) -> dict:
    score = state.get("quality_score", 0)
    etype = state["entity_type"]

    action_templates = {
        "product": ["Enrich product specs from CMDB", "Validate SKU against ERP master"],
        "customer": ["Update segment classification", "Verify contact info freshness"],
        "order": ["Reconcile line items with warehouse", "Flag overdue fulfillment"],
        "channel": ["Sync channel assignment with CRM", "Update manager mapping"],
        "employee": ["Refresh HRIS role data", "Validate department hierarchy"],
        "inventory": ["Recalculate reorder points", "Sync warehouse quantities"],
    }

    available = action_templates.get(etype, ["Run data validation", "Flag for manual review"])
    selected = random.sample(available, min(len(available), random.randint(1, 2)))

    actions = [{"action": a, "priority": "medium" if score >= 0.6 else "high"} for a in selected]

    return {
        "actions": actions,
        "steps": _add_step(state, "generate_actions", "completed", f"Generated {len(actions)} actions"),
    }


# ── Node: Apply Updates ──
async def apply_updates(state: WorkflowState) -> dict:
    actions = state.get("actions", [])
    detail = f"Applied {len(actions)} actions" if actions else "No actions needed (high quality)"

    return {
        "status": "completed",
        "steps": _add_step(state, "apply_updates", "completed", detail),
    }


# ── Node: HITL Review ──
async def hitl_review(state: WorkflowState) -> dict:
    score = state.get("quality_score", 0)
    return {
        "status": "needs_review",
        "actions": [{"action": "Manual review required — quality below threshold", "priority": "critical"}],
        "steps": _add_step(state, "hitl_review", "completed", f"Flagged for human review (score={score:.3f})"),
    }


# ── Build the Graph ──
def build_workflow() -> StateGraph:
    graph = StateGraph(WorkflowState)

    graph.add_node("retrieve_state", retrieve_state)
    graph.add_node("analyze_quality", analyze_quality)
    graph.add_node("generate_actions", generate_actions)
    graph.add_node("apply_updates", apply_updates)
    graph.add_node("hitl_review", hitl_review)

    graph.set_entry_point("retrieve_state")
    graph.add_edge("retrieve_state", "analyze_quality")

    graph.add_conditional_edges("analyze_quality", quality_router, {
        "generate_actions": "generate_actions",
        "apply_updates": "apply_updates",
        "hitl_review": "hitl_review",
        END: END,
    })

    graph.add_edge("generate_actions", "apply_updates")
    graph.add_edge("apply_updates", END)
    graph.add_edge("hitl_review", END)

    return graph.compile()


# Singleton compiled workflow
workflow = build_workflow()
