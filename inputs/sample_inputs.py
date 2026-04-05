"""
All test inputs for the ArcVault triage pipeline.

SAMPLE_MESSAGES    — 5 original assessment inputs
EXTENDED_MESSAGES  — 15 additional standard inputs (6–20)
EDGE_CASE_MESSAGES — 5 escalation / confidence edge cases (21–25)
MESSY_MESSAGES     — 5 noisy real-world inputs (26–30)
"""

# ---------------------------------------------------------------------------
# Original 5 assessment inputs
# ---------------------------------------------------------------------------

SAMPLE_MESSAGES = [
    {
        # 1: Bug Report — 403 login error after update
        "channel": "email",
        "sender": "jsmith@example.com",
        "subject": "Getting 403 error when logging in",
        "body": (
            "Hi, I tried logging in this morning and keep getting a 403 error. "
            "My account is arcvault.io/user/jsmith. This started after your update last Tuesday."
        ),
    },
    {
        # 2: Feature Request — bulk audit log export
        "channel": "web_form",
        "sender": None,
        "subject": None,
        "body": (
            "We'd love to see a bulk export feature for our audit logs. "
            "We're a compliance-heavy org and this would save us hours every month."
        ),
    },
    {
        # 3: Billing Issue — invoice discrepancy $1,240 vs $980 (escalates)
        "channel": "support_portal",
        "sender": "finance@clientcorp.com",
        "subject": "Invoice #8821 — incorrect charge",
        "body": (
            "Invoice #8821 shows a charge of $1,240 but our contract rate is $980/month. "
            "Can someone look into this?"
        ),
    },
    {
        # 4: Technical Question — SSO with Okta
        "channel": "email",
        "sender": "itadmin@example.org",
        "subject": "SSO configuration with Okta",
        "body": (
            "I'm not sure if this is the right place to ask, but is there a way "
            "to set up SSO with Okta? We're evaluating switching our auth provider."
        ),
    },
    {
        # 5: Incident/Outage — dashboard down, multiple users (escalates)
        "channel": "web_form",
        "sender": None,
        "subject": None,
        "body": (
            "Your dashboard stopped loading for us around 2pm EST. "
            "Checked our end — it's definitely on yours. Multiple users affected."
        ),
    },
]

# ---------------------------------------------------------------------------
# Extended standard inputs (6–20)
# ---------------------------------------------------------------------------

EXTENDED_MESSAGES = [
    {
        # 6: Incident/Outage — 502 API error affecting all scheduled jobs (escalates)
        "channel": "email",
        "sender": "devops@example.com",
        "subject": "502 Bad Gateway on /api/v2/reports",
        "body": (
            "Hi team, we're seeing a 502 Bad Gateway error when calling /api/v2/reports. "
            "This started about 30 minutes ago and is affecting all our scheduled jobs."
        ),
    },
    {
        # 7: Billing Issue — $2,300 vs $1,500 plan cap (escalates — billing > $500)
        "channel": "support_portal",
        "sender": "billing@clientorg.com",
        "subject": "Invoice #9912 — overcharged",
        "body": (
            "Invoice #9912 looks incorrect. We were billed $2,300 this month but our plan "
            "is capped at $1,500. Please verify."
        ),
    },
    {
        # 8: Feature Request — CSV export
        "channel": "web_form",
        "sender": None,
        "subject": None,
        "body": (
            "It would be really helpful if you could allow exporting reports in CSV format. "
            "Currently only PDF is available."
        ),
    },
    {
        # 9: Technical Question — API docs / integration help
        "channel": "email",
        "sender": "dev@partner.io",
        "subject": "API integration guidance",
        "body": (
            "Hello, I tried integrating ArcVault with our internal system but the API docs "
            "are a bit unclear. Do you have any detailed guide or examples?"
        ),
    },
    {
        # 10: Incident/Outage — entire team dashboard blocked (escalates)
        "channel": "support_portal",
        "sender": "ops@enterprise.com",
        "subject": "Dashboard down for entire team",
        "body": (
            "Our entire team is unable to access the dashboard. It just keeps spinning after login. "
            "This is blocking our operations right now."
        ),
    },
    {
        # 11: Bug Report — accidental environment deletion, possible data loss (escalates)
        "channel": "email",
        "sender": "admin@startup.io",
        "subject": "Accidentally deleted environment ENV-7781",
        "body": (
            "Hi, I accidentally removed one of our environments (env_id: ENV-7781). "
            "Is there any way to recover it?"
        ),
    },
    {
        # 12: Feature Request — role-based permissions (security impact → Medium)
        "channel": "web_form",
        "sender": None,
        "subject": None,
        "body": (
            "Can you add support for role-based permissions? "
            "Right now everyone has admin access which is risky."
        ),
    },
    {
        # 13: Billing Issue — double charge, ASAP refund (escalates — billing > $500 likely)
        "channel": "support_portal",
        "sender": "finance@corp.com",
        "subject": "Double charge — Txn ID TXN-55421",
        "body": (
            "We were charged twice for the same transaction (Txn ID: TXN-55421). "
            "Please process a refund ASAP."
        ),
    },
    {
        # 14: Technical Question — MFA / compliance
        "channel": "email",
        "sender": "security@compliance.org",
        "subject": "MFA support for user logins",
        "body": (
            "Is there a way to enable multi-factor authentication (MFA) for user logins? "
            "We need this for compliance reasons."
        ),
    },
    {
        # 15: Bug Report — slow performance (20+ sec reports)
        "channel": "web_form",
        "sender": None,
        "subject": None,
        "body": (
            "The system feels slower than usual today. "
            "Reports are taking 20+ seconds to load."
        ),
    },
    {
        # 16: Bug Report — 401 API auth error
        "channel": "support_portal",
        "sender": "api-team@company.com",
        "subject": "401 Unauthorized on API token",
        "body": (
            "Error 401 when trying to authenticate via API using our token. "
            "Token was working fine until yesterday."
        ),
    },
    {
        # 17: Technical Question — SDK availability
        "channel": "email",
        "sender": "engineer@techfirm.com",
        "subject": "Python / Java SDK availability",
        "body": (
            "Do you have any SDKs available for Python or Java? "
            "We're planning to integrate your platform."
        ),
    },
    {
        # 18: Feature Request — scheduled report generation
        "channel": "web_form",
        "sender": None,
        "subject": None,
        "body": (
            "It would be great if we could schedule automated report generation weekly."
        ),
    },
    {
        # 19: Bug Report — data mismatch in analytics (possible data integrity issue)
        "channel": "support_portal",
        "sender": "analytics@bigcorp.com",
        "subject": "Data mismatch in dashboard analytics",
        "body": (
            "We noticed data mismatch in analytics. Dashboard shows 12,000 records "
            "but actual count is closer to 9,000."
        ),
    },
    {
        # 20: Bug Report — plan upgrade not reflecting
        "channel": "email",
        "sender": "admin@newcustomer.io",
        "subject": "Plan upgrade limits not updating",
        "body": (
            "Hi, we upgraded our plan yesterday but the new limits are not reflecting "
            "in the dashboard."
        ),
    },
]

# ---------------------------------------------------------------------------
# Edge case inputs (21–25) — test escalation + confidence handling
# ---------------------------------------------------------------------------

EDGE_CASE_MESSAGES = [
    {
        # 21: Incident/Outage — complete platform down, all users, all regions (HIGH escalation)
        "channel": "email",
        "sender": "cto@enterprise.com",
        "subject": "URGENT: Platform completely down",
        "body": (
            "URGENT: Platform is completely down for all our users across regions. "
            "Nothing is working since 3:15 PM UTC."
        ),
    },
    {
        # 22: Ambiguous — intermittent data disappearance (low confidence expected)
        "channel": "support_portal",
        "sender": "user@confused.com",
        "subject": "Data disappearing and reappearing",
        "body": (
            "Not sure if this is a bug or expected, but sometimes data just disappears "
            "and reappears later."
        ),
    },
    {
        # 23: Incident/Outage — vague but high-urgency ("everything broken", "ASAP")
        "channel": "web_form",
        "sender": None,
        "subject": None,
        "body": (
            "Your service is not usable right now. Everything is broken. Fix this ASAP."
        ),
    },
    {
        # 24: Ambiguous — pricing inquiry (not support; low confidence expected)
        "channel": "email",
        "sender": "procurement@evaluator.com",
        "subject": "Enterprise pricing inquiry",
        "body": (
            "We're evaluating multiple vendors. Can you share pricing details for enterprise tier?"
        ),
    },
    {
        # 25: Ambiguous billing — vague, no amount (low confidence expected)
        "channel": "support_portal",
        "sender": "uncertain@client.com",
        "subject": "Billing seems off",
        "body": (
            "I think something is wrong with billing but not sure. "
            "Charges seem slightly higher than usual."
        ),
    },
]

# ---------------------------------------------------------------------------
# Messy / real-world noisy inputs (26–30)
# ---------------------------------------------------------------------------

MESSY_MESSAGES = [
    {
        # 26: Bug Report — informal, no error code, emoji
        "channel": "email",
        "sender": "frustrated@user.com",
        "subject": None,
        "body": "hey guys login not working again 😡 getting some error idk what it is pls fix",
    },
    {
        # 27: Bug Report — performance, very informal
        "channel": "web_form",
        "sender": None,
        "subject": None,
        "body": "dashboard slow… like VERY slow… takes forever to load charts",
    },
    {
        # 28: Billing Issue — abbreviated, vague reference, typos
        "channel": "support_portal",
        "sender": "acct@biz.co",
        "subject": None,
        "body": "Ref: INV-3321 / maybe wrong? amount seems off. can someone chk",
    },
    {
        # 29: Technical Question — SSO/Azure AD, vague and uncertain
        "channel": "email",
        "sender": "it@company.net",
        "subject": "SSO issue maybe?",
        "body": "We tried SSO... didn't work. maybe config issue? not sure. using Azure AD btw.",
    },
    {
        # 30: Feature Request — dark mode, emoji, casual
        "channel": "web_form",
        "sender": None,
        "subject": None,
        "body": "feature req: dark mode pls 🙏",
    },
]

# ---------------------------------------------------------------------------
# Combined lists (used by pipeline.py for full batch runs)
# ---------------------------------------------------------------------------

ALL_MESSAGES = SAMPLE_MESSAGES + EXTENDED_MESSAGES + EDGE_CASE_MESSAGES + MESSY_MESSAGES
