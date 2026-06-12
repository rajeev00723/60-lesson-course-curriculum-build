"""Async Jobs — Day 1: feeling the pain of inline slow work.

Two endpoints:
  GET /health      — fast by design (a heartbeat, no work)
  GET /sync-task   — deliberately slow: does 'kitchen work' inline and blocks

Run it:
    fastapi dev main.py

Then measure (see README) and watch a slow request stall the fast one.
"""

from __future__ import annotations

import time

from fastapi import FastAPI

app = FastAPI(title="Async Jobs — Day 1")


@app.get("/health")
def health() -> dict[str, str]:
    """Fast by design: no work, just a heartbeat."""
    return {"status": "ok"}


@app.get("/sync-task")
def sync_task(n: int = 4) -> dict[str, str]:
    """Deliberately slow: we do 'kitchen work' inline and make the caller wait.

    The optional `?n=` query param controls the sleep duration in seconds
    (Day 1 stretch goal). Defaults to 4 seconds.
    """
    started = time.perf_counter()
    time.sleep(n)  # pretend this is an email send / ML call / image resize
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {"status": "done", "blocked_for_ms": f"{elapsed_ms:.0f}"}
