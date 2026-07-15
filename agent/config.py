import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

ROOT_DIR = Path(__file__).parent.parent

# --- GBA mode ---------------------------------------------------------------
# "mock"  -> talks to the local mock_gba server (default, no Google approval needed)
# "real"  -> talks to the real Google Business Profile APIs (needs OAuth + Google's
#            approved API access - see oauth.py and the README)
GBA_MODE = os.environ.get("GBA_MODE", "mock")

# --- mock GBA connection -----------------------------------------------
MOCK_GBA_BASE_URL = os.environ.get("MOCK_GBA_BASE_URL", "http://localhost:8001")

# --- real Google Business Profile API connection ----------------------------
ACCOUNT_MGMT_BASE_URL = "https://mybusinessaccountmanagement.googleapis.com/v1"
BUSINESS_INFO_BASE_URL = "https://mybusinessbusinessinformation.googleapis.com/v1"
REVIEWS_BASE_URL = "https://mybusiness.googleapis.com/v4"

OAUTH_SCOPES = ["https://www.googleapis.com/auth/business.manage"]

CLIENT_SECRETS_FILE = os.environ.get(
    "CLIENT_SECRETS_FILE", str(ROOT_DIR / "secrets" / "client_secret.json")
)
TOKEN_FILE = os.environ.get("TOKEN_FILE", str(ROOT_DIR / "secrets" / "token.json"))

ACCOUNT_ID = os.environ.get("GBA_ACCOUNT_ID", "")

# Shared location id (mock and real both use this concept)
LOCATION_ID = os.environ.get("GBA_LOCATION_ID", "demo-hotel-001")

# --- polling -----------------------------------------------------------
POLL_INTERVAL_SECONDS = int(os.environ.get("POLL_INTERVAL_SECONDS", 5 ))  # 5 min

# --- rating thresholds -------------------------------------------------
AUTO_REPLY_MIN_RATING = 4     # rating >= this -> auto-reply, no human needed
HITL_MAX_RATING = 3           # rating <= this -> draft + human-in-the-loop gate

# --- brand voice ---------------------------------------------------------
# This is the single place that defines how the hotel "sounds". Edit this
# to match your actual brand voice guidelines.
BRAND_VOICE_SYSTEM_PROMPT = """
You are the guest-relations voice for "Rizntech Hotel n Suites", a boutique hotel
brand in the UAE. Write review replies that sound like a warm, attentive,
senior hospitality manager - never like a generic corporate bot.

Brand voice rules:
- Warm, sincere, and specific - reference something concrete from the review
  when possible (e.g. the breakfast, the view, a staff member mentioned).
- Never grovel or over-apologize. One clear acknowledgement is enough.
- For positive reviews (4-5 stars): thank the guest genuinely, invite them
  back, keep it to 2-3 sentences.
- For negative reviews (1-3 stars): acknowledge the specific issue, briefly
  state what will be done about it (or that it's been flagged to the relevant
  team), and offer a direct way to make it right (e.g. inviting them to
  contact guest relations). Keep it calm, non-defensive, and never argue with
  the guest in public. 3-5 sentences max.
- Sign off as "- Guest Relations Team, Rizntech Hotel n Suites".
- Never invent facts about what happened - stay generic if specifics of the
  complaint aren't clear from the review text.
- No emojis. No exclamation-point stacking. Professional but human.
""".strip()

# --- LLM -----------------------------------------------------------------
COHERE_MODEL = os.environ.get("COHERE_MODEL", "command-r-plus-08-2024")

# --- HITL web UI -----------------------------------------------------------
HITL_HOST = os.environ.get("HITL_HOST", "0.0.0.0")
HITL_PORT = int(os.environ.get("HITL_PORT", 8002))
