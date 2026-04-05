"""
FastAPI webhook server — real-time ingestion endpoint.

Usage:
    uv run uvicorn server:app --reload --port 8000

Endpoints:
    POST /ingest    — process a single message, returns the triage record
    GET  /health    — liveness check
    GET  /results   — return all records from triage_results.json
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.graph import graph
from src.models import InboundMessage, SourceChannel
from src.utils.config import OUTPUT_FILE

app = FastAPI(title="ArcVault Triage API", version="0.1.0")


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------

class IngestRequest(BaseModel):
    channel: str = "webhook"
    sender: Optional[str] = None
    subject: Optional[str] = None
    body: str


class IngestResponse(BaseModel):
    message_id: str
    status: str
    category: str
    priority: str
    confidence_score: int
    primary_queue: str
    escalated: bool
    escalation_reasons: list[str]
    summary: str
    destination: str


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest", response_model=IngestResponse)
def ingest(request: IngestRequest):
    try:
        channel = SourceChannel(request.channel)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid channel '{request.channel}'. "
                   f"Valid: {[c.value for c in SourceChannel]}",
        )

    message = InboundMessage(
        message_id=str(uuid.uuid4()),
        received_at=datetime.now(timezone.utc),
        channel=channel,
        sender=request.sender,
        subject=request.subject,
        body=request.body,
    )

    state = graph.invoke({"message": message})

    destination = "escalation" if state["escalated"] else "standard"

    return IngestResponse(
        message_id=message.message_id,
        status="processed",
        category=state["category"].value,
        priority=state["priority"].value,
        confidence_score=state["confidence_score"],
        primary_queue=state["primary_queue"].value,
        escalated=state["escalated"],
        escalation_reasons=state.get("escalation_reasons") or [],
        summary=state["summary"],
        destination=destination,
    )


@app.get("/results")
def get_results():
    output_path = Path(OUTPUT_FILE)
    if not output_path.exists():
        return []
    with open(output_path, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []
