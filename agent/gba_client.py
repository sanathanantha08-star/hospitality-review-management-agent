"""
GBA client - talks to either the mock server (default) or the real Google
Business Profile APIs, controlled by GBA_MODE in agent/config.py (or the
GBA_MODE env var).

This is the ONLY file that needs to change when you move from the mock to
a real, Google-approved GBP integration - the rest of the pipeline
(processor.py, llm.py, db.py, the HITL dashboard) is unaffected either way.
"""

import requests

from agent import config


def fetch_reviews():
    if config.GBA_MODE == "real":
        return _fetch_reviews_real()
    return _fetch_reviews_mock()


def post_reply(review_id: str, reply_text: str):
    if config.GBA_MODE == "real":
        return _post_reply_real(review_id, reply_text)
    return _post_reply_mock(review_id, reply_text)


# ---------------------------------------------------------------------------
# Mock mode (default) - talks to mock_gba/app.py
# ---------------------------------------------------------------------------
def _fetch_reviews_mock():
    resp = requests.get(
        f"{config.MOCK_GBA_BASE_URL}/v1/locations/{config.LOCATION_ID}/reviews",
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()["reviews"]


def _post_reply_mock(review_id: str, reply_text: str):
    resp = requests.put(
        f"{config.MOCK_GBA_BASE_URL}/v1/locations/{config.LOCATION_ID}/reviews/{review_id}/reply",
        json={"comment": reply_text},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# Real mode - talks to the actual Google Business Profile APIs.
# Requires: Google-approved API access + a completed OAuth flow (see
# agent/oauth.py and the README's setup walkthrough). ACCOUNT_ID and
# LOCATION_ID must be real values from your approved GBP.
# ---------------------------------------------------------------------------
def _real_headers():
    from agent.oauth import get_credentials
    creds = get_credentials()
    return {"Authorization": f"Bearer {creds.token}"}


def _fetch_reviews_real():
    url = (
        f"{config.REVIEWS_BASE_URL}/accounts/{config.ACCOUNT_ID}"
        f"/locations/{config.LOCATION_ID}/reviews"
    )
    resp = requests.get(url, headers=_real_headers(), timeout=15)
    resp.raise_for_status()
    data = resp.json()
    # Normalize the real API's review shape to match the mock's shape so
    # processor.py doesn't need to know which mode it's running in.
    reviews = []
    for r in data.get("reviews", []):
        reviews.append(
            {
                "review_id": r["reviewId"],
                "location_id": config.LOCATION_ID,
                "reviewer_name": r.get("reviewer", {}).get("displayName", "Guest"),
                "rating": _star_rating_to_int(r.get("starRating", "FIVE")),
                "comment": r.get("comment", ""),
                "create_time": r.get("createTime"),
                "reply_comment": r.get("reviewReply", {}).get("comment"),
                "reply_time": r.get("reviewReply", {}).get("updateTime"),
            }
        )
    return reviews


def _post_reply_real(review_id: str, reply_text: str):
    url = (
        f"{config.REVIEWS_BASE_URL}/accounts/{config.ACCOUNT_ID}"
        f"/locations/{config.LOCATION_ID}/reviews/{review_id}/reply"
    )
    resp = requests.put(url, headers=_real_headers(), json={"comment": reply_text}, timeout=15)
    resp.raise_for_status()
    return resp.json()


def _star_rating_to_int(star_rating: str) -> int:
    mapping = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5}
    return mapping.get(star_rating, 5)
