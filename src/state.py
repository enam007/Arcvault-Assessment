from __future__ import annotations

from typing import Optional
from typing_extensions import TypedDict

from src.models import Category, InboundMessage, Priority, Queue


class PipelineState(TypedDict):
    """
    Shared state that flows through every LangGraph node.
    Each node reads what it needs and returns updated keys.
    """
    # Set by ingest node
    message: InboundMessage

    # Set by classify_enrich node
    category: Optional[Category]
    priority: Optional[Priority]
    confidence_score: Optional[int]       # 0–100
    core_issue: Optional[str]
    extracted_identifiers: Optional[dict]
    urgency_signal: Optional[str]
    summary: Optional[str]
    model_used: Optional[str]
    processing_duration_ms: Optional[int]

    # Set by router node
    primary_queue: Optional[Queue]
    fallback_applied: Optional[bool]

    # Set by escalation node
    escalated: Optional[bool]
    escalation_reasons: Optional[list[str]]
