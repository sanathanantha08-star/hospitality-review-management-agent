# Hospitality Review Reply Agent

An agent that watches a hotel's Google Business Profile reviews and replies
in a configured brand voice:
- **Rating >= 4** -> generates a brand-voice reply and **auto-publishes** it immediately.
- **Rating <= 3** -> generates a brand-voice **draft**, then holds it at a
  **human-in-the-loop (HITL) gate**. A human reviews/edits it in the admin
  dashboard; only on approval does it publish back to the review.

  ...

## 🎥 Demo.  

Watch the complete end-to-end demonstration here:

**https://drive.google.com/file/d/1lVKXzqAVczXev7vRTcoLogfxjyGfXXPQ/view?usp=sharing**

The demo covers:
- Mock Google Business Profile review panel
- Automatic AI replies for 4★–5★ Google reviews
- Human-in-the-loop approval workflow for 1★–3★ reviews
- Reputation analytics dashboard
- End-to-end review publishing back to the mock GBA
- Seeding new reviews and triggering the processing pipeline

Only reviews with `source == "Google"` are ever touched by the agent - owner
replies are a Google Business Profile feature, so a couple of Tripadvisor/
Trip.com reviews are included in the mock purely for visual variety (matching
a real aggregated hotel listing), and are correctly left alone by the pipeline.

Ships with:
- A **mock Google Business Account (GBA) server** styled to closely match a
  real aggregated hotel reviews panel - local dev/testing only, no Google
  approval needed.
- An **admin dashboard** with reputation analytics (rating trend, rating
  distribution, sentiment split, reply pipeline stats) plus the HITL
  approval queue.

**Important:** the mock is for local development only. Google's real
Business Profile API requires a verified, 60+ day-old business profile and
a manually-approved API access request - see "Going to a real GBA" below.

## What's inside

```
hospitality-agent/
├── mock_gba/                 # local mock of the Google Business Profile API
│   ├── app.py                  # FastAPI server: list/reply/seed reviews
│   └── static/index.html        # lookalike review-panel UI, auto-refreshes
├── agent/
│   ├── config.py                 # brand voice prompt, thresholds, mode switch
│   ├── gba_client.py               # talks to mock OR real GBA (config-driven)
│   ├── oauth.py                     # real Google OAuth2 flow (for later)
│   ├── llm.py                        # brand-voice reply generation (Cohere)
│   ├── db.py                          # local state: processed reviews + HITL queue
│   ├── processor.py                    # core logic: classify & route each review
│   └── scheduler.py                     # polls every 5 min (configurable)
├── hitl/
│   ├── analytics.py           # aggregates reviews + pipeline stats for the dashboard
│   ├── app.py                  # dashboard API (analytics, pending queue, decide)
│   └── static/index.html        # admin dashboard UI (charts + approval queue)
├── requirements.txt
├── .env                     # already has your Cohere key filled in
└── .env.example
```

## Quickstart

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

`.env` already has your `COHERE_API_KEY` and `COHERE_MODEL` filled in - no
need to edit anything to get real brand-voice replies. Treat this `.env` as
a secret; don't commit it or share this zip publicly with the key still in it.

Open **three terminals** (all from the project root, with the venv active):

**Terminal 1 - the mock GBA server:**
```bash
uvicorn mock_gba.app:app --port 8001 --reload
```
Visit http://localhost:8001 - 10 seeded sample reviews (8 Google, 1
Tripadvisor, 1 Trip.com), plus a "seed a test review" panel at the bottom.

**Terminal 2 - the agent (polls every 5 minutes by default):**
```bash
python -m agent.scheduler
```
Runs one cycle immediately on startup, then every `POLL_INTERVAL_SECONDS`
(default 300 = 5 min; lower it in `.env` to test faster, e.g. `30`). Watch
the logs: Google 4-5 star reviews get auto-replied instantly; Google 1-3
star reviews get queued for human review; Tripadvisor/Trip.com reviews are
skipped entirely.

**Terminal 3 - the admin dashboard:**
```bash
uvicorn hitl.app:app --port 8002 --reload
```
Visit http://localhost:8002 - reputation analytics (rating trend, rating
distribution, sentiment split, pipeline stats) plus every pending review
with its AI-drafted brand-voice reply. Edit the draft if you want, then
**Approve & Publish** (posts to the mock GBA) or **Reject**.

Refresh http://localhost:8001 and the reply appears under that review.

## Testing the pipeline quickly

Seed a new review either from the panel at the bottom of `localhost:8001`,
or via curl:

```bash
curl -X POST http://localhost:8001/v1/_seed/reviews \
  -H "Content-Type: application/json" \
  -d '{"reviewer_name": "Test Guest", "rating": 2, "comment": "The room was too cold and the wifi kept dropping.", "source": "Google"}'
```

Then trigger a cycle immediately instead of waiting for the poll interval:
```bash
python3 -c "from agent.processor import run_once; run_once()"
```

## Configuring your brand voice

Everything about how replies "sound" lives in one place:
`agent/config.py` -> `BRAND_VOICE_SYSTEM_PROMPT`. Edit it, restart the
agent, and every new reply uses the updated voice.

## Adjusting thresholds

Also in `agent/config.py`:
```python
AUTO_REPLY_MIN_RATING = 4   # >= this rating -> auto-publish
HITL_MAX_RATING = 3         # <= this rating -> human approval required
```

## About the analytics

Sentiment in the dashboard is a simple, transparent heuristic tied directly
to star rating (4-5 = positive, 3 = neutral, 1-2 = negative), not a separate
LLM classification call - cheap, deterministic, good enough for a
reputation-trend view. If you want per-category sentiment (room/food/staff/
ambience) later, that needs richer input data than star rating + comment
alone - a natural next step once you're capturing structured feedback-form
data (as in the guest checkout QR flow from your architecture) to enrich it.

## Going to a real GBA later

Real Google Business Profile access is a manual, Google-approved process,
not a config flag - you'll need:
1. A real, verified Business Profile, active 60+ days, with a matching
   business website.
2. A Google Cloud project with OAuth consent screen + credentials.
3. A formal API access request submitted to Google (approval takes days
   to weeks).

Once approved:
1. Download your OAuth client credentials to `secrets/client_secret.json`.
2. Set `GBA_MODE=real` in `.env`, plus `GBA_ACCOUNT_ID` and
   `GBA_LOCATION_ID` from your approved profile.
3. Run the one-time OAuth consent flow (`agent/oauth.py` ->
   `run_authorization_flow()`) to generate `secrets/token.json`.

`agent/gba_client.py` is the only file that changes behavior - it already
has both mock and real code paths, switched by `GBA_MODE`.
