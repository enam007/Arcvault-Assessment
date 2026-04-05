"""
CLI entry point — batch-processes all 5 sample inputs through the LangGraph pipeline.

Usage:
    uv run python pipeline.py

Switch provider:
    LLM_PROVIDER=openai uv run python pipeline.py
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from src.graph import graph
from src.models import InboundMessage, SourceChannel
from inputs.sample_inputs import SAMPLE_MESSAGES


def run_single(message: InboundMessage) -> dict:
    """Run one message through the compiled LangGraph and return the final state."""
    state = graph.invoke({"message": message})
    return state


def print_result(state: dict, index: int) -> None:
    msg = state["message"]
    print(
        f"[{index}] {msg.message_id[:8]}  "
        f"Category: {state['category'].value:<22}  "
        f"Priority: {state['priority'].value:<8}  "
        f"Queue: {state['primary_queue'].value:<14}  "
        f"Escalated: {state['escalated']}  "
        f"Confidence: {state['confidence_score']}%"
    )
    if state["escalated"]:
        for reason in state["escalation_reasons"]:
            print(f"          ↳ {reason}")


def main() -> None:
    print("=" * 80)
    print("ArcVault Triage Pipeline — processing 5 sample inputs")
    print("=" * 80)

    for i, msg_data in enumerate(SAMPLE_MESSAGES, start=1):
        message = InboundMessage(
            message_id=str(uuid.uuid4()),
            received_at=datetime.now(timezone.utc),
            channel=SourceChannel(msg_data["channel"]),
            sender=msg_data.get("sender"),
            subject=msg_data.get("subject"),
            body=msg_data["body"],
        )
        state = run_single(message)
        print_result(state, i)

    print("=" * 80)
    print("Results written to outputs/triage_results.json")


if __name__ == "__main__":
    main()
