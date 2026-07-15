"""
OAuth 2.0 for the real Google Business Profile APIs.

This does NOT work until:
  1. You have a Google Cloud project with the Business Profile APIs enabled.
  2. Your API access request has been approved by Google (see README.md).
  3. You've downloaded your OAuth client credentials JSON from Cloud Console
     (APIs & Services -> Credentials -> OAuth client ID -> Desktop app) and
     saved it at secrets/client_secret.json.

Run once, interactively, from a machine with a browser:
    python -m scripts.authorize

That opens a browser consent screen, and on success writes secrets/token.json.
Every other script (discover_locations.py, the agent itself) reuses that
token file and auto-refreshes it - no browser needed after the first time.
"""

import os

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from agent.config import CLIENT_SECRETS_FILE, TOKEN_FILE, OAUTH_SCOPES


def get_credentials() -> Credentials:
    """Return valid, auto-refreshed credentials. Raises if no token exists yet -
    run scripts/authorize.py first."""
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, OAUTH_SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save_token(creds)
        return creds

    raise RuntimeError(
        "No valid Google OAuth token found. Run `python -m scripts.authorize` "
        "once (interactively, in a browser) to authorize this app against your "
        "Google Business Profile, then re-run this."
    )


def run_authorization_flow() -> Credentials:
    """Interactive first-time authorization. Opens a local browser window."""
    if not os.path.exists(CLIENT_SECRETS_FILE):
        raise FileNotFoundError(
            f"Missing {CLIENT_SECRETS_FILE}. Download your OAuth client "
            f"credentials from Google Cloud Console (APIs & Services -> "
            f"Credentials -> Create Credentials -> OAuth client ID -> "
            f"Desktop app) and save the JSON there. See README.md."
        )
    flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, OAUTH_SCOPES)
    creds = flow.run_local_server(port=0)
    _save_token(creds)
    return creds


def _save_token(creds: Credentials):
    os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())
