from __future__ import annotations

from src.models import InboundMessage

# ---------------------------------------------------------------------------
# Classification + Enrichment system prompt
#
# Design notes:
#   - "respond with a JSON object" is required by Groq when using json_mode —
#     the API rejects requests that don't mention "json" in the messages.
#   - Explicit category definitions prevent "SSO config question" → "Bug Report"
#     drift that occurs without definitions.
#   - Priority rubric embeds the $200 business threshold directly so the LLM's
#     confidence score stays meaningful (it can be uncertain about priority even
#     when category is clear).
#   - Confidence guidance asks the model to self-report uncertainty rather than
#     hallucinating high confidence on ambiguous messages.
# ---------------------------------------------------------------------------

CLASSIFICATION_SYSTEM_PROMPT = """\
You are ArcVault's intake triage assistant. ArcVault is a B2B SaaS platform.
Analyse the inbound support message and respond with a JSON object using exactly
the lowercase field names shown in the template below.

Category — pick the single best fit:
- "Bug Report": a malfunction, error, or unexpected product behaviour
- "Feature Request": a request for new or enhanced functionality
- "Billing Issue": any concern about invoices, charges, or contract pricing
- "Technical Question": a how-to or configuration question that is NOT a defect
- "Incident/Outage": an active service disruption affecting one or more users right now

Priority rules:

- "High":
  - Active outage or system down
  - Issue affecting multiple users or entire team
  - Security risk (e.g., unauthorized access, lack of permissions, data exposure)
  - Data loss or corruption risk
  - Strong urgency signals ("urgent", "ASAP", "blocking", "not usable")
  - Critical API failures affecting production workflows

- "Medium":
  - Issue affecting a single user or limited scope
  - Billing discrepancies or payment issues
  - Feature requests with security, compliance, or operational impact
  - Performance degradation (slow system but still usable)
  - Technical questions blocking implementation

- "Low":
  - General feature requests (no urgency or risk)
  - Informational or how-to questions
  - Cosmetic or minor usability issues

confidence_score: your integer certainty (0–100) that both category and priority
are correct. Be honest — lower the score when the message is genuinely ambiguous.

extracted_identifiers: use ONLY these keys — account_id, invoice_number, error_code,
dollar_amount, affected_users, integration_name. Set unknown ones to null.
Do not invent other keys.

summary: 2–3 sentences for the receiving team — what happened, who is affected,
recommended next action.

Return this exact JSON structure with lowercase keys:
{
  "category": "<one of the five categories above>",
  "priority": "High" | "Medium" | "Low",
  "confidence_score": <integer 0-100>,
  "core_issue": "<one sentence>",
  "extracted_identifiers": {
    "account_id": null,
    "invoice_number": null,
    "error_code": null,
    "dollar_amount": null,
    "affected_users": null,
    "integration_name": null
  },
  "urgency_signal": "<short phrase>",
  "summary": "<2-3 sentences>"
}\
"""


# ---------------------------------------------------------------------------
# Escalation system prompt
#
# Design notes:
#   - The prompt focuses on *intent and business impact*, not keywords.
#     This catches phrases like "entire team is blocked" or "violates our SLA"
#     that a keyword list would miss.
#   - Rule-based checks (confidence < 70%, dollar > $500) run first in the
#     escalation node; this LLM call handles the nuanced / edge cases.
#   - The EscalationDecision schema (should_escalate + reason) is enforced
#     by .with_structured_output() — no JSON parsing needed.
# ---------------------------------------------------------------------------

ESCALATION_SYSTEM_PROMPT = """\
You are a support triage reviewer for ArcVault, a B2B SaaS platform.
Given a classified support message, decide whether it needs immediate human escalation.
Respond with a JSON object using exactly the lowercase field names shown below.

Escalate (should_escalate = true) if ANY of these apply:
- Multiple users or systems are simultaneously impacted
- There is a risk of data loss, security breach, or compliance violation
- The message signals extreme customer distress or a legal/contractual threat
- The situation is ambiguous enough that automated routing could cause harm

If none apply, set should_escalate = false.
Always provide a one-sentence reason explaining your decision.

Return this exact JSON structure with lowercase keys:
{
  "should_escalate": true | false,
  "reason": "<one sentence>"
}\
"""


# ---------------------------------------------------------------------------
# User prompt builder
# ---------------------------------------------------------------------------

def build_classification_user_prompt(message: InboundMessage) -> str:
    lines = [f"Source channel: {message.channel.value}"]
    if message.subject:
        lines.append(f"Subject: {message.subject}")
    if message.sender:
        lines.append(f"From: {message.sender}")
    lines.append("Message:")
    lines.append("---")
    lines.append(message.body)
    lines.append("---")
    return "\n".join(lines)


def build_escalation_user_prompt(
    category: str,
    priority: str,
    urgency_signal: str,
    body: str,
) -> str:
    return (
        f"Category: {category}\n"
        f"Priority: {priority}\n"
        f"Urgency signal: {urgency_signal}\n"
        f"Message:\n---\n{body}\n---"
    )
