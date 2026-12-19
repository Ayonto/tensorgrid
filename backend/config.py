"""Reads .env (next to this file) and exposes database settings."""
import os

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

ON_RENDER = os.getenv("RENDER") == "true"
DATABASE_URL: str = os.getenv("DATABASE_URL", "").strip()
DB_SSL: bool = os.getenv("DB_SSL", "true").strip().lower() in ("1", "true", "yes", "on")
DB_SSL_CA: str | None = (os.getenv("DB_SSL_CA", "").strip() or None)

# ── Sign-in (Google OAuth = shared infrastructure, configured by Member-3) ──
# Web client ID from Google Cloud Console → APIs & Services → Credentials.
GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "").strip()
# Local development only: lets you sign in as any seeded user without Google,
# and keeps the old X-User-Id header working for Postman. Set false in production.
DEV_LOGIN: bool = not ON_RENDER and os.getenv("DEV_LOGIN", "false").strip().lower() in ("1", "true", "yes", "on")
SESSION_DAYS: int = int(os.getenv("SESSION_DAYS", "7"))

# ── F4 · AI resource estimation (Member-1) ──
# Google AI Studio API key. Server-side only — never sent to the browser.
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.6-flash").strip() or "gemini-3.6-flash"

# ── F5 · Worker agent & telemetry (Member-2) ──
# How often agents report, and how many missed reports mark a node offline.
AGENT_REPORT_SECONDS: int = int(os.getenv("AGENT_REPORT_SECONDS", "10"))
AGENT_MISSED_REPORTS: int = int(os.getenv("AGENT_MISSED_REPORTS", "3"))

# ── F6 · Google Drive workspaces (Member-3) ──
# Same OAuth client as sign-in; the secret is needed to exchange Drive authorization
# codes for refresh tokens. Server-side only.
GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()

# F7. Public developer credentials from shurjoPay's sandbox integration guide.
# The gateway host is fixed in shurjopay.py. Never use production credentials.
SHURJOPAY_USERNAME = os.getenv("SHURJOPAY_USERNAME", "sp_sandbox").strip()
SHURJOPAY_PASSWORD = os.getenv("SHURJOPAY_PASSWORD", "pyyk97hu&6u6").strip()
SHURJOPAY_PREFIX = os.getenv("SHURJOPAY_PREFIX", "NOK").strip()
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").strip().rstrip("/")
