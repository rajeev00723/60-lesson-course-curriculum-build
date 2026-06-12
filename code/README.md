# async-jobs — companion code

Runnable code for the course **Build a Distributed Async Job Processing Service with
Python & FastAPI**. The project grows one lesson at a time. Each lesson has a matching
git tag — check out `day-NN` to get the exact state of the code for that lesson.

```bash
git checkout day-01   # the state of the code at Day 1
```

## Day 1 — feeling the pain

A minimal FastAPI app with one fast endpoint and one deliberately slow one, so you can
feel why slow work doesn't belong inside a request.

### Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Run

```bash
fastapi dev main.py
```

The API is now at http://localhost:8000 (interactive docs at `/docs`).

### Try it

```bash
# Fast — returns almost instantly
curl localhost:8000/health
# {"status":"ok"}

# Slow — blocks for 4 seconds before responding
curl "localhost:8000/sync-task"
# {"status":"done","blocked_for_ms":"4001"}

# Control the sleep duration with ?n=
curl "localhost:8000/sync-task?n=2"
```

### Feel the blocking

The whole point of Day 1. Fire several slow requests, then time a health check while
they run — `/health` gets stuck behind them because the sync task ties up FastAPI's
thread pool.

```bash
python load_test.py --count 50 --n 2          # hammer the slow endpoint
python load_test.py --path /health --count 50 # compare: the fast endpoint under load
```

Keep the numbers it prints. Once the slow work moves to a background worker later in
the course, you'll run this again and compare.

## Files

| File | What it is |
|---|---|
| `main.py` | The FastAPI app: `/health` and `/sync-task` |
| `load_test.py` | Fires concurrent requests and reports the latency spread |
| `requirements.txt` | Dependencies |

## Lesson

The full write-up for this code is **Day 1: Why Background Jobs?** in the course.
