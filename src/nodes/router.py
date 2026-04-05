from __future__ import annotations

from src.models import Category, Queue
from src.state import PipelineState
from src.utils.config import ESCALATION_CONFIDENCE_THRESHOLD

# Pure Python mapping — no LLM calls, no I/O.
# IT/Security handles Technical Questions because the most common tech questions
# in a B2B SaaS context (SSO, SAML, permissions, auth providers) sit at the
# intersection of IT and security configuration.
CATEGORY_TO_QUEUE: dict[Category, Queue] = {
    Category.BUG_REPORT: Queue.ENGINEERING,
    Category.FEATURE_REQUEST: Queue.PRODUCT,
    Category.BILLING_ISSUE: Queue.BILLING,
    Category.TECHNICAL_QUESTION: Queue.IT_SECURITY,
    Category.INCIDENT_OUTAGE: Queue.ENGINEERING,
}


def run(state: PipelineState) -> PipelineState:
    """
    Router node — maps category to destination queue.

    Low-confidence fallback: when the model is uncertain (< threshold) the
    record is sent to the Review queue and fallback_applied is set True.
    The escalation node will also flag it for human attention.
    """
    category = state["category"]
    confidence = state["confidence_score"]

    if confidence < ESCALATION_CONFIDENCE_THRESHOLD:
        primary_queue = Queue.REVIEW
        fallback_applied = True
    else:
        primary_queue = CATEGORY_TO_QUEUE[category]
        fallback_applied = False

    return {
        **state,
        "primary_queue": primary_queue,
        "fallback_applied": fallback_applied,
    }
