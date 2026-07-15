"""
Local state for the agent:
  - which reviews we've already processed (so we don't reply twice)
  - the HITL queue of drafted replies awaiting human approval
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "agent_state.db"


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
            CREATE TABLE IF NOT EXISTS processed_reviews (
                review_id TEXT PRIMARY KEY,
                rating INTEGER,
                handled_as TEXT,          -- 'auto_replied' | 'hitl_queued'
                processed_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS hitl_queue (
                review_id TEXT PRIMARY KEY,
                location_id TEXT,
                reviewer_name TEXT,
                rating INTEGER,
                comment TEXT,
                draft_reply TEXT,
                status TEXT DEFAULT 'pending',  -- pending | approved | edited_approved | rejected | published
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                decided_at TEXT
            )
            """
        )


def already_processed(review_id: str) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT 1 FROM processed_reviews WHERE review_id = ?", (review_id,)
        ).fetchone()
    return row is not None


def mark_processed(review_id: str, rating: int, handled_as: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO processed_reviews (review_id, rating, handled_as) VALUES (?, ?, ?)",
            (review_id, rating, handled_as),
        )


def queue_for_hitl(review: dict, draft_reply: str):
    with get_conn() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO hitl_queue
               (review_id, location_id, reviewer_name, rating, comment, draft_reply, status)
               VALUES (?, ?, ?, ?, ?, ?, 'pending')""",
            (
                review["review_id"],
                review["location_id"],
                review["reviewer_name"],
                review["rating"],
                review["comment"],
                draft_reply,
            ),
        )


def list_pending_hitl():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM hitl_queue WHERE status = 'pending' ORDER BY created_at ASC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_hitl_item(review_id: str):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM hitl_queue WHERE review_id = ?", (review_id,)
        ).fetchone()
    return dict(row) if row else None


def update_hitl_status(review_id: str, status: str, final_reply: str = None):
    with get_conn() as conn:
        if final_reply is not None:
            conn.execute(
                """UPDATE hitl_queue SET status = ?, draft_reply = ?,
                   decided_at = CURRENT_TIMESTAMP WHERE review_id = ?""",
                (status, final_reply, review_id),
            )
        else:
            conn.execute(
                "UPDATE hitl_queue SET status = ?, decided_at = CURRENT_TIMESTAMP WHERE review_id = ?",
                (status, review_id),
            )


init_db()
