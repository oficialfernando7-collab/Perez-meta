"""
Central place for every environment variable the backend reads.
Nothing in here has secrets baked in — everything comes from env vars
you set on your host (Render -> service -> Environment).
"""

import os


def _split(v: str) -> list[str]:
    return [x.strip() for x in v.split(",") if x.strip()]


# ---- CORS / dashboard access ----
CORS_ORIGINS = _split(os.environ.get("CORS_ORIGINS", "*"))

# Shared secret your dashboard sends as ?key=... or an X-Api-Key header.
# Leave unset while testing locally; set it before going live.
DASHBOARD_API_KEY = os.environ.get("DASHBOARD_API_KEY", "")

# Separate secret for the /calls/webhook endpoint, since that one is
# called by a third-party AI calling platform, not your dashboard.
CALLS_WEBHOOK_SECRET = os.environ.get("CALLS_WEBHOOK_SECRET", "")

# ---- Netlify lead-form intake ----
NETLIFY_TOKEN = os.environ.get("NETLIFY_TOKEN", "")
NETLIFY_SITE_ID = os.environ.get("NETLIFY_SITE_ID", "")
INTAKE_FORM_NAME = os.environ.get("INTAKE_FORM_NAME", "perez-intake")

# ---- Database ----
# Defaults to a local SQLite file. On a host with an ephemeral filesystem
# (e.g. Render's free plan) this resets on every deploy — set DATABASE_URL
# to a real Postgres connection string for anything you need to keep.
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./agency.db")

# ---- AI (Anthropic) ----
# Powers call-transcript summarization and AI-drafted quote line items.
# Both features degrade gracefully to simple heuristics if this is unset.
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")

# ---- Outbound email (SMTP) ----
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
EMAIL_FROM = os.environ.get("EMAIL_FROM", SMTP_USER)
EMAIL_FROM_NAME = os.environ.get("EMAIL_FROM_NAME", "Perez Digital")

# ---- Company info shown on quotes/proposals and in emails ----
COMPANY_NAME = os.environ.get("COMPANY_NAME", "Perez Digital")
COMPANY_EMAIL = os.environ.get("COMPANY_EMAIL", EMAIL_FROM)
COMPANY_PHONE = os.environ.get("COMPANY_PHONE", "")
COMPANY_WEBSITE = os.environ.get("COMPANY_WEBSITE", "")

# ---- Quotes / proposals ----
QUOTE_TAX_RATE = float(os.environ.get("QUOTE_TAX_RATE", "0"))
QUOTE_VALID_DAYS = int(os.environ.get("QUOTE_VALID_DAYS", "14"))

# ---- Automation behavior ----
AUTO_WELCOME_EMAIL = os.environ.get("AUTO_WELCOME_EMAIL", "true").lower() == "true"
# Days-after-lead-created offsets to schedule follow-up emails at.
FOLLOW_UP_DAYS = [int(x) for x in _split(os.environ.get("FOLLOW_UP_DAYS", "1,3,7"))]
