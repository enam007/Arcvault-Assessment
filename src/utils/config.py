import os
from dotenv import load_dotenv

load_dotenv()

# Provider names
PROVIDER_GROQ = "groq"
PROVIDER_OPENAI = "openai"

# Default models
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"

# API Keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Active provider (read from env, fallback to groq)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", PROVIDER_GROQ)
LLM_MODEL = os.getenv("LLM_MODEL",DEFAULT_GROQ_MODEL)  # optional override; None means use provider default

# Escalation thresholds
ESCALATION_CONFIDENCE_THRESHOLD = 70   # below this → escalate
ESCALATION_BILLING_THRESHOLD = 500     # dollar amount above this → escalate

# Output file path
OUTPUT_FILE = "outputs/triage_results.json"
