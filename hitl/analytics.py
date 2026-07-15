"""
Aggregates review + pipeline data for the admin dashboard's analytics view.

Sentiment here is a simple, transparent heuristic tied directly to star
rating (4-5 = positive, 3 = neutral, 1-2 = negative) rather than a separate
LLM classification call - cheap, deterministic, and good enough for a
reputation-trend view. Swap in an LLM-based sentiment tag later if you want
per-category (room/food/staff) breakdowns instead of just overall rating.
"""

from collections import defaultdict
from datetime import datetime

from agent import db
from agent.gba_client import fetch_reviews


def _sentiment_for_rating(rating: int) -> str:
    if rating >= 4:
        return "positive"
    if rating == 3:
        return "neutral"
    return "negative"


def get_analytics():
    reviews = [r for r in fetch_reviews() if r.get("source", "Google") == "Google"]

    total = len(reviews)
    avg_rating = round(sum(r["rating"] for r in reviews) / total, 2) if total else 0

    rating_distribution = {str(i): 0 for i in range(1, 6)}
    sentiment_counts = {"positive": 0, "neutral": 0, "negative": 0}
    by_day = defaultdict(list)

    for r in reviews:
        rating_distribution[str(r["rating"])] += 1
        sentiment_counts[_sentiment_for_rating(r["rating"])] += 1
        day = r["create_time"][:10]  # YYYY-MM-DD
        by_day[day].append(r["rating"])

    trend = [
        {"date": day, "avg_rating": round(sum(ratings) / len(ratings), 2), "count": len(ratings)}
        for day, ratings in sorted(by_day.items())
    ]

    pending = db.list_pending_hitl()
    with db.get_conn() as conn:
        auto_replied = conn.execute(
            "SELECT COUNT(*) AS c FROM processed_reviews WHERE handled_as = 'auto_replied'"
        ).fetchone()["c"]
        published = conn.execute(
            "SELECT COUNT(*) AS c FROM hitl_queue WHERE status = 'published'"
        ).fetchone()["c"]
        rejected = conn.execute(
            "SELECT COUNT(*) AS c FROM hitl_queue WHERE status = 'rejected'"
        ).fetchone()["c"]

    return {
        "total_reviews": total,
        "avg_rating": avg_rating,
        "rating_distribution": rating_distribution,
        "sentiment_counts": sentiment_counts,
        "trend": trend,
        "pipeline": {
            "auto_replied": auto_replied,
            "pending_approval": len(pending),
            "published_after_review": published,
            "rejected": rejected,
        },
    }
