"""
Runs the review-processing loop every POLL_INTERVAL_SECONDS (default 5 min).

Usage:
    python -m agent.scheduler
"""

import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.blocking import BlockingScheduler

from agent.config import POLL_INTERVAL_SECONDS
from agent.processor import run_once

log = logging.getLogger("agent.scheduler")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")


def job():
    try:
        run_once()
    except Exception:
        log.exception("Error while processing reviews")


if __name__ == "__main__":
    log.info("Starting hospitality review agent. Polling every %s seconds.", POLL_INTERVAL_SECONDS)
    job()  # run once immediately on startup, then on the interval
    scheduler = BlockingScheduler()
    scheduler.add_job(
        job,
        "interval",
        seconds=POLL_INTERVAL_SECONDS,
        next_run_time=datetime.now() + timedelta(seconds=POLL_INTERVAL_SECONDS),
    )
    scheduler.start()
