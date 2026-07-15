"""
Hotel admin dashboard: reputation analytics + the human-in-the-loop
approval queue for sub-4-star reviews.

Run:
    uvicorn hitl.app:app --port 8002 --reload
Then open http://localhost:8002
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from agent import db
from agent.processor import publish_approved
from hitl.analytics import get_analytics

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Hotel Admin Dashboard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class DecisionIn(BaseModel):
    action: str  # "approve" | "reject"
    final_reply: str = ""


@app.get("/api/analytics")
def analytics():
    return get_analytics()


@app.get("/api/pending")
def pending():
    return {"pending": db.list_pending_hitl()}


@app.post("/api/pending/{review_id}/decide")
def decide(review_id: str, body: DecisionIn):
    item = db.get_hitl_item(review_id)
    if not item:
        raise HTTPException(404, "No pending item with that review_id")

    if body.action == "approve":
        publish_approved(review_id, body.final_reply)
    elif body.action == "reject":
        db.update_hitl_status(review_id, "rejected")
    else:
        raise HTTPException(400, "action must be 'approve' or 'reject'")

    return {"status": "ok"}


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def root():
    return FileResponse(str(STATIC_DIR / "index.html"))
