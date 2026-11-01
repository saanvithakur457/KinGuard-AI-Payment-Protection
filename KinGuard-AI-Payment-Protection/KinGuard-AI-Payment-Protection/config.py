"""Central settings. Every secret comes from environment variables (.env locally,
the host's dashboard when deployed). Nothing secret is ever written in code."""
import os

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

# ---- PayPal (Sandbox only) ----
PAYPAL_CLIENT_ID = os.getenv("PAYPAL_CLIENT_ID", "").strip()
PAYPAL_CLIENT_SECRET = os.getenv("PAYPAL_CLIENT_SECRET", "").strip()
PAYPAL_BASE_URL = os.getenv("PAYPAL_BASE_URL", "https://api-m.sandbox.paypal.com").rstrip("/")

# ---- AI provider (Claude API by Anthropic) ----
AI_API_KEY = (os.getenv("AI_API_KEY") or os.getenv("ANTHROPIC_API_KEY") or "").strip()
AI_MODEL = os.getenv("AI_MODEL", "claude-sonnet-5-5").strip()

# ---- Storage and limits ----
DB_PATH = os.path.join(BASE_DIR, "database", "kinguard.db")
MAX_MESSAGE_CHARS = 2000
MAX_AMOUNT = 10000.00
RATE_LIMIT_PER_MINUTE = 12  # applies to AI and self-test calls

_PLACEHOLDERS = {"", "your_sandbox_client_id", "your_sandbox_client_secret", "your_ai_key"}


def paypal_configured() -> bool:
    return PAYPAL_CLIENT_ID not in _PLACEHOLDERS and PAYPAL_CLIENT_SECRET not in _PLACEHOLDERS


def paypal_is_sandbox() -> bool:
    return "sandbox" in PAYPAL_BASE_URL


def paypal_enabled() -> bool:
    """Only ever enabled for the Sandbox. A live URL is refused on purpose."""
    return paypal_configured() and paypal_is_sandbox()


def ai_enabled() -> bool:
    return AI_API_KEY not in _PLACEHOLDERS
