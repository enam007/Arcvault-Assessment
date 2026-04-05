from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from src.models import TriageRecord
from src.state import PipelineState
from src.utils.config import OUTPUT_FILE


def _build_record(state: PipelineState, destination: str) -> TriageRecord:
    message = state["message"]
    return TriageRecord(
        message_id=message.message_id,
        received_at=message.received_at,
        processed_at=datetime.now(timezone.utc),
        channel=message.channel,
        sender=message.sender,
        subject=message.subject,
        raw_body=message.body,
        category=state["category"],
        priority=state["priority"],
        confidence_score=state["confidence_score"],
        core_issue=state["core_issue"],
        extracted_identifiers=state.get("extracted_identifiers") or {},
        urgency_signal=state["urgency_signal"],
        summary=state["summary"],
        primary_queue=state["primary_queue"],
        fallback_applied=state.get("fallback_applied", False),
        escalated=state.get("escalated", False),
        escalation_reasons=state.get("escalation_reasons") or [],
        model_used=state.get("model_used", ""),
        processing_duration_ms=state.get("processing_duration_ms", 0),
        destination=destination,
    )


def _atomic_append(record: TriageRecord) -> None:
    """
    Append a record to the JSON array file atomically.
    Writes to a .tmp file then renames — prevents a corrupt file if the
    process is killed mid-write.
    """
    output_path = Path(OUTPUT_FILE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Read existing records
    if output_path.exists():
        with open(output_path, "r", encoding="utf-8") as f:
            try:
                records = json.load(f)
            except json.JSONDecodeError:
                records = []
    else:
        records = []

    records.append(json.loads(record.model_dump_json()))

    # Write to temp then rename (atomic on most OSes)
    tmp_path = output_path.with_suffix(".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, default=str)

    os.replace(tmp_path, output_path)


def run_standard(state: PipelineState) -> PipelineState:
    """Writer node for the standard (non-escalated) path."""
    record = _build_record(state, destination="standard")
    _atomic_append(record)
    return state


def run_escalation(state: PipelineState) -> PipelineState:
    """Writer node for the escalation path."""
    record = _build_record(state, destination="escalation")
    _atomic_append(record)
    return state
