from __future__ import annotations

import uuid
from datetime import datetime, timezone

from src.models import InboundMessage, SourceChannel
from src.state import PipelineState


def run(state: PipelineState) -> PipelineState:
    """
    Ingest node — stamps message_id and received_at onto the message.

    Accepts a PipelineState whose 'message' may be a raw dict (from the
    FastAPI webhook or Streamlit form) or an already-constructed InboundMessage.
    """
    message = state["message"]

    # Accept either a dict payload or a pre-built InboundMessage
    if isinstance(message, dict):
        message = InboundMessage(
            message_id=message.get("message_id") or str(uuid.uuid4()),
            received_at=message.get("received_at") or datetime.now(timezone.utc),
            channel=SourceChannel(message.get("channel", "webhook")),
            sender=message.get("sender"),
            subject=message.get("subject"),
            body=message["body"],
        )
    else:
        # Ensure message_id and received_at are set (pipeline.py sets them,
        # but be defensive for direct graph.invoke() calls)
        if not message.message_id:
            message = message.model_copy(update={"message_id": str(uuid.uuid4())})
        if not message.received_at:
            message = message.model_copy(
                update={"received_at": datetime.now(timezone.utc)}
            )

    return {**state, "message": message}
