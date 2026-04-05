from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class Category(str, Enum):
    BUG_REPORT = "Bug Report"
    FEATURE_REQUEST = "Feature Request"
    BILLING_ISSUE = "Billing Issue"
    TECHNICAL_QUESTION = "Technical Question"
    INCIDENT_OUTAGE = "Incident/Outage"


class Priority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class Queue(str, Enum):
    ENGINEERING = "Engineering"
    BILLING = "Billing"
    PRODUCT = "Product"
    IT_SECURITY = "IT/Security"
    ESCALATION = "Escalation"
    REVIEW = "Review"  # low-confidence fallback


class SourceChannel(str, Enum):
    EMAIL = "email"
    WEB_FORM = "web_form"
    SUPPORT_PORTAL = "support_portal"
    WEBHOOK = "webhook"


# ---------------------------------------------------------------------------
# Ingestion model
# ---------------------------------------------------------------------------

class InboundMessage(BaseModel):
    message_id: str          # uuid4, assigned by ingest node
    received_at: datetime    # UTC, assigned by ingest node
    channel: SourceChannel
    sender: str | None = None
    subject: str | None = None
    body: str


# ---------------------------------------------------------------------------
# Structured LLM output — used with .with_structured_output()
# ---------------------------------------------------------------------------

class ExtractedIdentifiers(BaseModel):
    """Sparse — only fields present in the message are populated."""

    # Coerce numbers to strings — the LLM sometimes returns affected_users or
    # error_code as integers (e.g. 1, 403) instead of strings ("1", "403").
    model_config = ConfigDict(coerce_numbers_to_str=True)

    account_id: str | None = Field(default=None, description="User or account identifier")
    invoice_number: str | None = Field(default=None, description="Invoice or order number")
    error_code: str | None = Field(default=None, description="HTTP or application error code")
    dollar_amount: float | None = Field(default=None, description="Monetary amount mentioned")
    affected_users: str | None = Field(default=None, description="Number or description of affected users")
    integration_name: str | None = Field(default=None, description="Third-party integration mentioned (e.g. Okta, Slack)")


class ClassificationResult(BaseModel):
    """Structured output schema for the classify_enrich LLM call."""
    category: Category = Field(description="Message category — pick the single best fit")
    priority: Priority = Field(description="Triage priority based on business impact")

    @field_validator("category", "priority", mode="before")
    @classmethod
    def _normalise_case(cls, v: object) -> object:
        """Title-case the value before enum matching so 'feature request' → 'Feature Request'."""
        if isinstance(v, str):
            return v.title()
        return v
    confidence_score: int = Field(
        ge=0, le=100,
        description="Your certainty (0-100) that category and priority are correct. Be honest."
    )
    core_issue: str = Field(description="One neutral sentence stating the problem")
    extracted_identifiers: ExtractedIdentifiers = Field(
        description="Key entities from the message. Leave unknown fields as null."
    )
    urgency_signal: str = Field(description="Short phrase (3-8 words) naming the most urgent aspect")
    summary: str = Field(description="2-3 sentences for the receiving team: what happened, who is affected, recommended next action")


class EscalationDecision(BaseModel):
    """Structured output schema for the escalation LLM call."""
    should_escalate: bool = Field(description="True if this message requires immediate human review")
    reason: str = Field(description="One sentence explaining the escalation decision")


# ---------------------------------------------------------------------------
# Final output record
# ---------------------------------------------------------------------------

class TriageRecord(BaseModel):
    """Flat record written to triage_results.json. One object per message."""
    # Identity
    message_id: str
    received_at: datetime
    processed_at: datetime
    channel: SourceChannel
    sender: str | None
    subject: str | None
    raw_body: str

    # Classification (from LLM)
    category: Category
    priority: Priority
    confidence_score: int
    core_issue: str
    extracted_identifiers: dict
    urgency_signal: str
    summary: str

    # Routing (from router node)
    primary_queue: Queue
    fallback_applied: bool

    # Escalation (from escalation node)
    escalated: bool
    escalation_reasons: list[str]

    # Meta
    model_used: str
    processing_duration_ms: int
    destination: str  # "standard" | "escalation"
