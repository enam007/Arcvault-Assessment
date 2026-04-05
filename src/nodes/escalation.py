from __future__ import annotations

import os

from langchain_core.messages import HumanMessage, SystemMessage

from src.models import EscalationDecision
from src.prompts import ESCALATION_SYSTEM_PROMPT, build_escalation_user_prompt
from src.state import PipelineState
from src.utils.config import (
    ESCALATION_BILLING_THRESHOLD,
    ESCALATION_CONFIDENCE_THRESHOLD,
    LLM_MODEL,
    LLM_PROVIDER,
)
from src.utils.llm_client import LLMFactory

# Lazy cache keyed by API key — mirrors classify_enrich.py pattern.
# Created on first use so the Streamlit UI can inject a key at runtime.
_llm_cache: dict[str, object] = {}


def _get_llm():
    api_key = os.environ.get("GROQ_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    if api_key not in _llm_cache:
        base = LLMFactory().get_llm_model(LLM_PROVIDER, LLM_MODEL)
        _llm_cache[api_key] = base.with_structured_output(
            EscalationDecision, method="json_mode"
        )
    return _llm_cache[api_key]


def run(state: PipelineState) -> PipelineState:
    """
    Hybrid escalation node.

    Phase 1 — Rule-based checks (fast, deterministic):
      - Confidence score below threshold
      - Billing dollar amount above threshold

    Phase 2 — LLM-based check (nuanced intent detection):
      - Catches phrasing that rules miss: "entire team blocked", "SLA breach",
        "losing revenue every minute", etc.

    Either phase can trigger escalation (OR gate). All matching reasons are
    collected for the audit trail — the receiving team sees everything.
    """
    reasons: list[str] = []

    # --- Rule 1: Low model confidence ---
    confidence = state["confidence_score"]
    if confidence < ESCALATION_CONFIDENCE_THRESHOLD:
        reasons.append(
            f"Low confidence score ({confidence}%) — routing may be incorrect"
        )

    # --- Rule 2: High-value billing amount ---
    identifiers = state.get("extracted_identifiers") or {}
    dollar_amount = identifiers.get("dollar_amount")
    if dollar_amount is not None:
        try:
            if float(dollar_amount) > ESCALATION_BILLING_THRESHOLD:
                reasons.append(
                    f"Billing amount ${dollar_amount:.2f} exceeds "
                    f"${ESCALATION_BILLING_THRESHOLD} escalation threshold"
                )
        except (ValueError, TypeError):
            pass

    # --- Rule 3: LLM-based intent assessment ---
    decision: EscalationDecision = _get_llm().invoke([
        SystemMessage(content=ESCALATION_SYSTEM_PROMPT),
        HumanMessage(content=build_escalation_user_prompt(
            category=str(state["category"].value if state.get("category") else ""),
            priority=str(state["priority"].value if state.get("priority") else ""),
            urgency_signal=state.get("urgency_signal") or "",
            body=state["message"].body,
        )),
    ])
    if decision.should_escalate:
        reasons.append(f"LLM assessment: {decision.reason}")

    return {
        **state,
        "escalated": bool(reasons),
        "escalation_reasons": reasons,
    }
