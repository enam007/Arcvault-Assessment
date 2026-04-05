from __future__ import annotations

import os
import time

from langchain_core.messages import HumanMessage, SystemMessage

from src.models import ClassificationResult
from src.prompts import CLASSIFICATION_SYSTEM_PROMPT, build_classification_user_prompt
from src.state import PipelineState
from src.utils.config import LLM_MODEL, LLM_PROVIDER
from src.utils.llm_client import LLMFactory

# Lazy cache keyed by API key string.
# The LLM is not created at import time — it is created on first use with
# whatever API key is currently set in the environment. This allows the
# Streamlit UI to inject a key at runtime without requiring a module reload.
_llm_cache: dict[str, object] = {}


def _get_llm():
    api_key = os.environ.get("GROQ_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    if api_key not in _llm_cache:
        base = LLMFactory().get_llm_model(LLM_PROVIDER, LLM_MODEL)
        _llm_cache[api_key] = base.with_structured_output(
            ClassificationResult, method="json_mode"
        )
    return _llm_cache[api_key]


def run(state: PipelineState) -> PipelineState:
    """
    classify_enrich node — single LLM call that returns a ClassificationResult.

    Merging classification, enrichment, and summarisation into one call avoids
    latency stacking (3 sequential calls) and keeps the error surface minimal.
    """
    message = state["message"]
    start = time.monotonic()

    result: ClassificationResult = _get_llm().invoke([
        SystemMessage(content=CLASSIFICATION_SYSTEM_PROMPT),
        HumanMessage(content=build_classification_user_prompt(message)),
    ])

    elapsed_ms = int((time.monotonic() - start) * 1000)

    return {
        **state,
        "category": result.category,
        "priority": result.priority,
        "confidence_score": result.confidence_score,
        "core_issue": result.core_issue,
        "extracted_identifiers": result.extracted_identifiers.model_dump(exclude_none=True),
        "urgency_signal": result.urgency_signal,
        "summary": result.summary,
        "model_used": f"{LLM_PROVIDER}/{LLM_MODEL or 'default'}",
        "processing_duration_ms": elapsed_ms,
    }
