"""
Thin wrapper around the Cohere Chat API for generating brand-voice review replies.

Requires the COHERE_API_KEY environment variable to be set. If it's not
set, falls back to a simple templated reply so the rest of the pipeline
(scraper -> classifier -> HITL -> publisher) can still be demoed end-to-end
without an API key.
"""

import os

from agent.config import BRAND_VOICE_SYSTEM_PROMPT, COHERE_MODEL

_client = None


def _get_client():
    global _client
    if _client is None:
        import cohere
        _client = cohere.ClientV2(api_key=os.environ.get("COHERE_API_KEY"))
    return _client


def _fallback_reply(reviewer_name: str, rating: int, comment: str) -> str:
    """Used only if no COHERE_API_KEY is configured - keeps the demo runnable."""
    if rating >= 4:
        return (
            f"Dear {reviewer_name}, thank you so much for your kind words - we're "
            f"thrilled you enjoyed your stay with us. We can't wait to welcome you "
            f"back soon.\n- Guest Relations Team, Rizntech Hotel n Suites"
        )
    return (
        f"Dear {reviewer_name}, thank you for taking the time to share this feedback. "
        f"We're sorry your experience fell short of what you should expect from us, "
        f"and we've flagged this with the relevant team. Please reach out to our "
        f"guest relations desk directly so we can make this right.\n"
        f"- Guest Relations Team, Rizntech Hotel n Suites"
    )


def generate_reply(reviewer_name: str, rating: int, comment: str) -> str:
    """Generate a review reply in the configured brand voice."""
    if not os.environ.get("COHERE_API_KEY"):
        return _fallback_reply(reviewer_name, rating, comment)

    client = _get_client()
    user_prompt = (
        f"Guest name: {reviewer_name}\n"
        f"Star rating: {rating}/5\n"
        f"Review text: \"{comment}\"\n\n"
        f"Write the reply to post publicly under this review."
    )
    resp = client.chat(
        model=COHERE_MODEL,
        messages=[
            {"role": "system", "content": BRAND_VOICE_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    # ClientV2 chat responses return content as a list of typed blocks.
    parts = [block.text for block in resp.message.content if block.type == "text"]
    return "".join(parts).strip()
