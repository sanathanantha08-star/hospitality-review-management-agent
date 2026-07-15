"""
MOCK Google Business Account (GBA) server - for local development/testing ONLY.

This is a stand-in for the real Google Business Profile API so you can build
and demo the full agent pipeline (scrape -> classify -> brand voice ->
HITL gate -> publish) without needing real GBP API access, which requires a
verified business profile and a Google-approved access request - a real,
manual process this mock does not and cannot replace.

Note: only reviews with source="Google" are ever auto-replied to or sent
to the HITL queue by the agent. Owner replies are a Google Business Profile
feature - they don't apply to reviews aggregated from other platforms
(Tripadvisor, Trip.com, etc.), so a couple of those are included here purely
for visual variety, matching what a real aggregated hotel listing looks like.

Endpoints:
  GET  /v1/locations/{location_id}/reviews              -> list all reviews
  GET  /v1/locations/{location_id}/reviews/{review_id}   -> one review
  PUT  /v1/locations/{location_id}/reviews/{review_id}/reply   -> post/update reply
  DELETE /v1/locations/{location_id}/reviews/{review_id}/reply -> remove reply
  POST /v1/_seed/reviews                                 -> test helper: add a new
                                                             review, as if a guest
                                                             just posted one
  GET  /                                                 -> the lookalike frontend

Run:
    uvicorn mock_gba.app:app --port 8001 --reload
"""

import random
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

DB_PATH = Path(__file__).parent / "gba.db"
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Mock Google Business Account API (local dev only)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                review_id TEXT PRIMARY KEY,
                location_id TEXT NOT NULL,
                reviewer_name TEXT NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT NOT NULL,
                create_time TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'Google',
                trip_type TEXT,
                reply_comment TEXT,
                reply_time TEXT
            )
            """
        )


HOTEL_NAME = "Rizntech Hotel n Suites"

# (name, rating, comment, source, trip_type, days_ago)
SAMPLE_REVIEWS = [
    ("Ahmed Khalid", 5, "We would like to express our heartfelt gratitude to the entire staff for a wonderful stay! From check-in, we felt truly welcome. The hotel has a very pleasant, calm and cozy atmosphere, and the staff is always smiling.", "Google", "Holiday | Family", 1),
    ("Priya Sharma", 4, "Great location and very clean rooms. Check-in took a little while but everything else was smooth and the breakfast spread was excellent.", "Google", "Business | Solo", 2),
    ("Mohammed Rashid", 2, "Room was not ready at check-in and the AC was broken all night. Very disappointed for the price we paid, and nobody followed up the next morning.", "Google", "Holiday | Couple", 3),
    ("Fatima Al Ali", 5, "Best hotel experience in Abu Dhabi so far, the concierge team is incredible and helped us book a private tour. Will definitely come back.", "Google", "Holiday | Family", 4),
    ("John Davis", 1, "Rude front desk staff and the room smelled of smoke despite booking a non-smoking room. Would not recommend to anyone.", "Google", "Business | Solo", 5),
    ("Layla Hussain", 3, "Decent for the price but nothing special. Wifi was patchy in the room and breakfast options were quite limited by day 2.", "Google", "Holiday | Couple", 6),
    ("Omar Tariq", 5, "Incredible view from the rooftop and the concierge helped us book an amazing desert safari. Five stars, no complaints at all.", "Google", "Holiday | Friends", 7),
    ("Sara Mansour", 2, "Billed twice for the same night, still waiting on a refund a week later. Someone from management please call me back.", "Google", "Business | Solo", 9),
    ("Khalid Nasser", 4, "Solid stay overall. Room was spacious and the gym was well equipped. Only downside was slow elevator service during peak hours.", "Google", "Business | Solo", 10),
    ("Amina Yusuf", 5, "Celebrated our anniversary here and the staff arranged a lovely surprise in the room. Truly memorable, thank you.", "Google", "Holiday | Couple", 11),
    ("Robert Kim", 3, "Rooms were clean but quite small for the price. Location is convenient though, close to the mall and metro.", "Google", "Business | Solo", 12),
    ("Noura Saeed", 1, "Air conditioning didn't work for two nights and maintenance never showed up despite three calls to the front desk.", "Google", "Holiday | Family", 13),
    ("Hassan Ibrahim", 5, "Exceptional service from the moment we arrived. The pool area is beautiful and breakfast had a great variety.", "Google", "Holiday | Family", 15),
    ("Emma Wilson", 4, "Comfortable beds and a great rooftop bar. Check-out was slow but everything else was smooth.", "Google", "Holiday | Friends", 16),
    ("Yousef Al Amri", 2, "The room had a musty smell and housekeeping missed our room one day entirely. Expected more for a 4-star property.", "Google", "Business | Solo", 18),
    ("Deepa Nair", 5, "Wonderful hospitality, the staff remembered our names by day two. Would recommend to anyone visiting Dubai.", "Google", "Holiday | Family", 19),
    ("Marcus Chen", 3, "Average experience. Nothing wrong exactly, but nothing that stood out either. Wifi speed was inconsistent.", "Google", "Business | Solo", 20),
    ("Reem Al Farsi", 5, "Absolutely loved our stay, the spa treatment was fantastic and the staff went out of their way to help with restaurant recommendations.", "Google", "Holiday | Couple", 22),
    ("Tariq Mahmoud", 1, "Overcharged on the final bill and it took two emails to get a response. Room itself was fine but the billing issue soured the whole trip.", "Google", "Business | Solo", 24),
    ("Grace Okafor", 4, "Really nice property, close to everything we needed. Breakfast could use more variety but overall a good stay.", "Google", "Holiday | Family", 26),
    ("Faisal Al Balushi", 5, "Top-tier service from start to finish. The concierge helped us change our flight and arranged transport with no hassle at all.", "Google", "Business | Solo", 28),
    ("Chloe Martin", 2, "Noisy street-facing room made it hard to sleep, and we weren't offered a room change when we asked at check-in.", "Google", "Holiday | Couple", 29),
    ("kavyashreen2026", 5, "I had a wonderful stay at this hotel. The rooms were clean, comfortable, and well maintained. The staff were friendly, polite, and always ready to help.", "Tripadvisor", None, 8),
    ("Trip.com Member", 1, "Everything was terrible. There is construction nearby, clubs, and constant noise from cars all night long.", "Trip.com", None, 14),
]


def seed_if_empty():
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM reviews").fetchone()["c"]
        if count > 0:
            return
        for name, rating, comment, source, trip_type, days_ago in SAMPLE_REVIEWS:
            create_ts = time.time() - days_ago * 86400 - random.randint(0, 20_000)
            conn.execute(
                """INSERT INTO reviews
                   (review_id, location_id, reviewer_name, rating, comment, create_time, source, trip_type)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(uuid.uuid4()),
                    "demo-hotel-001",
                    name,
                    rating,
                    comment,
                    time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(create_ts)),
                    source,
                    trip_type,
                ),
            )


init_db()
seed_if_empty()


class ReplyIn(BaseModel):
    comment: str


class SeedReviewIn(BaseModel):
    location_id: str = "demo-hotel-001"
    reviewer_name: str
    rating: int
    comment: str
    source: str = "Google"
    trip_type: str | None = None


@app.get("/v1/locations/{location_id}/reviews")
def list_reviews(location_id: str):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM reviews WHERE location_id = ? ORDER BY create_time DESC",
            (location_id,),
        ).fetchall()
    return {"reviews": [dict(r) for r in rows], "hotel_name": HOTEL_NAME}


@app.get("/v1/locations/{location_id}/reviews/{review_id}")
def get_review(location_id: str, review_id: str):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM reviews WHERE location_id = ? AND review_id = ?",
            (location_id, review_id),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Review not found")
    return dict(row)


@app.put("/v1/locations/{location_id}/reviews/{review_id}/reply")
def upsert_reply(location_id: str, review_id: str, body: ReplyIn):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM reviews WHERE location_id = ? AND review_id = ?",
            (location_id, review_id),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Review not found")
        conn.execute(
            "UPDATE reviews SET reply_comment = ?, reply_time = ? WHERE review_id = ?",
            (body.comment, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), review_id),
        )
    return {"status": "ok", "review_id": review_id, "reply_comment": body.comment}


@app.delete("/v1/locations/{location_id}/reviews/{review_id}/reply")
def delete_reply(location_id: str, review_id: str):
    with get_conn() as conn:
        conn.execute(
            "UPDATE reviews SET reply_comment = NULL, reply_time = NULL WHERE review_id = ?",
            (review_id,),
        )
    return {"status": "ok"}


@app.post("/v1/_seed/reviews")
def seed_review(body: SeedReviewIn):
    """Test helper: drop a brand-new review in, as if a guest just posted one."""
    if not (1 <= body.rating <= 5):
        raise HTTPException(400, "rating must be between 1 and 5")
    review_id = str(uuid.uuid4())
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO reviews
               (review_id, location_id, reviewer_name, rating, comment, create_time, source, trip_type)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                review_id,
                body.location_id,
                body.reviewer_name,
                body.rating,
                body.comment,
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                body.source,
                body.trip_type,
            ),
        )
    return {"status": "ok", "review_id": review_id}


@app.get("/api/hotel")
def hotel_info():
    return {"name": HOTEL_NAME, "location_id": "demo-hotel-001"}


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def root():
    return FileResponse(str(STATIC_DIR / "index.html"))
