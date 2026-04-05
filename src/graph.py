from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from src.nodes import classify_enrich, escalation, ingest, router, writer
from src.state import PipelineState


def _escalation_router(state: PipelineState) -> str:
    """Conditional edge: route to escalation or standard queue."""
    return "escalation_queue" if state.get("escalated") else "standard_queue"


def build_graph():
    g = StateGraph(PipelineState)

    # --- Nodes ---
    g.add_node("ingest",           ingest.run)
    g.add_node("classify_enrich",  classify_enrich.run)
    g.add_node("route",            router.run)
    g.add_node("escalation_check", escalation.run)
    g.add_node("standard_queue",   writer.run_standard)
    g.add_node("escalation_queue", writer.run_escalation)

    # --- Edges ---
    g.add_edge(START,              "ingest")
    g.add_edge("ingest",           "classify_enrich")
    g.add_edge("classify_enrich",  "route")
    g.add_edge("route",            "escalation_check")

    # Conditional branch after escalation check
    g.add_conditional_edges("escalation_check", _escalation_router)

    g.add_edge("standard_queue",   END)
    g.add_edge("escalation_queue", END)

    return g.compile()


# Compiled graph — import this in pipeline.py, server.py, and streamlit_app.py
graph = build_graph()
