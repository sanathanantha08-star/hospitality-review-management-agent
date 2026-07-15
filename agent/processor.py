import logging

from agent import db
from agent.config import AUTO_REPLY_MIN_RATING, HITL_MAX_RATING
from agent.gba_client import fetch_reviews, post_reply
from agent.llm import generate_reply

log = logging.getLogger("agent.processor")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")


def run_once():
    """One polling cycle: fetch reviews, route each unseen one."""
    reviews = fetch_reviews()
    new_count = 0

    for review in reviews:
        review_id = review["review_id"]
        if db.already_processed(review_id):
            continue

        # Owner replies are a Google Business Profile feature - they don't
        # apply to reviews aggregated from other platforms (Tripadvisor,
        # Trip.com, etc.), so we only ever act on Google-sourced reviews.
        if review.get("source", "Google") != "Google":
            db.mark_processed(review_id, review["rating"], "skipped_non_google")
            continue

        new_count += 1
        rating = review["rating"]
        reviewer_name = review["reviewer_name"]
        comment = review["comment"]

        if rating >= AUTO_REPLY_MIN_RATING:
            # Positive review: generate brand-voice reply and post immediately.
            reply_text = generate_reply(reviewer_name, rating, comment)
            post_reply(review_id, reply_text)
            db.mark_processed(review_id, rating, "auto_replied")
            log.info("AUTO-REPLIED to %s-star review from %s (%s)", rating, reviewer_name, review_id)

        elif rating <= HITL_MAX_RATING:
            # Negative/neutral review: draft a reply, but hold for human approval.
            draft = generate_reply(reviewer_name, rating, comment)
            db.queue_for_hitl(review, draft)
            db.mark_processed(review_id, rating, "hitl_queued")
            log.info("QUEUED for human review: %s-star review from %s (%s)", rating, reviewer_name, review_id)

        else:
            # Shouldn't happen with the current thresholds (4/3 are adjacent),
            # but default to the safer path (human review) if it ever does.
            draft = generate_reply(reviewer_name, rating, comment)
            db.queue_for_hitl(review, draft)
            db.mark_processed(review_id, rating, "hitl_queued")
            log.info("QUEUED (default) for human review: %s-star review (%s)", rating, review_id)

    if new_count == 0:
        log.info("No new reviews this cycle.")
    return new_count


def publish_approved(review_id: str, final_reply_text: str):
    """Called by the HITL UI once a human approves (with or without edits)."""
    post_reply(review_id, final_reply_text)
    db.update_hitl_status(review_id, "published", final_reply_text)
    log.info("PUBLISHED human-approved reply for review %s", review_id)
