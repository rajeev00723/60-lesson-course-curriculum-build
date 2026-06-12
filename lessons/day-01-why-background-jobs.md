# Day 1: Why Background Jobs?

> **Module 1 — Foundations: Async, FastAPI & Why Queues Exist** · Lesson 1 of 60
> _Some work doesn't belong in a web request. Today we feel exactly why — in milliseconds._

<!-- SUBSTACK SETTINGS
Subtitle: The request/response cycle and what doesn't belong in it
Access: Free
Repo branch/tag: day-01
Estimated read: 7 min · Estimated build: 20 min
-->

---

## Where we are

This is Day 1, so there's nothing to build on yet — except a frustration you've
probably already met. You added a feature that sends a welcome email, or resizes an
upload, or calls some slow third-party API, and suddenly your snappy endpoint takes
four seconds to respond. The user stares at a spinner. Your server holds a connection
open doing nothing but waiting.

The question this lesson answers: **what kind of work has no business living inside a
request, and how do you tell?**

**By the end of today you'll be able to:**
- Explain why the request/response cycle is the wrong place for slow work
- Identify which operations should be pushed to the background
- Feel the pain firsthand with a deliberately slow endpoint you build and measure

---

## The concept

A web server's request/response cycle is a **promise to be fast**. A client opens a
connection, sends a request, and waits — holding that connection — until you respond.
Every millisecond you spend is a millisecond the client waits and a slot of server
capacity you can't give to anyone else.

**The mental model: a request handler is a cashier, not a kitchen.** A cashier should
take your order and hand you a receipt in seconds. If the cashier walks into the back
to cook your meal while the entire line waits behind you, the whole store grinds to a
halt. Slow work belongs in the kitchen — out of band, done by someone else, with a way
to find out when it's ready.

Here's what a "fast" request looks like versus a "slow" one that's doing kitchen work
in the cashier's seat:

![diagram](images/day-01-fast-vs-slow.png)

<!-- SUBSTACK: upload images/day-01-fast-vs-slow.png here. Mermaid source below is for the GitHub repo only — Substack does not render it. -->

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API (handler)
    participant X as Slow thing<br/>(email / API / ML)

    rect rgb(230, 245, 230)
    note over C,A: The GOOD case — fast response
    C->>A: POST /signup
    A-->>C: 201 Created (12 ms)
    end

    rect rgb(250, 230, 230)
    note over C,X: The BAD case — slow work inline
    C->>A: POST /signup
    A->>X: send welcome email...
    X-->>A: ...done (4,000 ms)
    A-->>C: 201 Created (4,012 ms) 😖
    end
```

So which work is "kitchen work"? A reliable rule of thumb — push it to the background
when **any** of these is true:

- **It's slow.** Sending email, calling third-party APIs, processing media, running ML
  inference. Anything measured in seconds, not milliseconds.
- **It can fail and should be retried.** The user shouldn't get a 500 because a flaky
  downstream had a bad moment.
- **The user doesn't need the result to continue.** They need to know the signup
  succeeded — not to wait while the welcome email is delivered.
- **It fans out.** One action triggers ten side effects. Don't make the user pay for
  all ten.

If the user genuinely needs the result *right now* to proceed — a payment
authorization, a login check — that stays inline. Everything else is a candidate for
the kitchen.

### What we're building over the next 60 days

Before we feel the pain, here's the destination. We're going to build a real
distributed job processing service, by hand first and with the real ecosystem later:

![diagram](images/day-01-system-overview.png)

<!-- SUBSTACK: upload images/day-01-system-overview.png here. Mermaid source below is for the GitHub repo only — Substack does not render it. -->

```mermaid
flowchart LR
    subgraph Plane["Control plane"]
        API["FastAPI<br/>POST /jobs"]
    end
    subgraph Broker["Broker"]
        Q[("Queue<br/>Redis → RabbitMQ")]
    end
    subgraph Fleet["Worker fleet"]
        W1["Worker 1"]
        W2["Worker 2"]
        W3["Worker N"]
    end
    DB[("Job state<br/>Postgres")]

    API -->|enqueue| Q
    API -.->|persist| DB
    Q -->|dequeue| W1 & W2 & W3
    W1 & W2 & W3 -.->|update status| DB

    style API fill:#e3f2fd
    style Q fill:#fff3e0
    style DB fill:#f3e5f5
```

Today we build the very first box on the left — and deliberately break it — so every
piece we add later has a reason to exist.

---

## The code

Let's scaffold a minimal FastAPI app with two endpoints: a `/health` check, and a
deliberately slow `/sync-task` that does its slow work *inline* so we can measure the
damage.

First, set up the project:

```bash
mkdir async-jobs && cd async-jobs
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install "fastapi[standard]"
```

Now the app:

```python
# main.py
from __future__ import annotations

import time

from fastapi import FastAPI

app = FastAPI(title="Async Jobs — Day 1")


@app.get("/health")
def health() -> dict[str, str]:
    """Fast by design: no work, just a heartbeat."""
    return {"status": "ok"}


@app.get("/sync-task")
def sync_task() -> dict[str, str]:
    """Deliberately slow: we do 'kitchen work' inline and make the caller wait."""
    started = time.perf_counter()
    time.sleep(4)  # pretend this is an email send / ML call / image resize
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {"status": "done", "blocked_for_ms": f"{elapsed_ms:.0f}"}
```

Run it:

```bash
fastapi dev main.py
```

Now measure both endpoints. Open a second terminal:

```bash
# Fast — returns instantly
time curl -s localhost:8000/health
# {"status":"ok"}
# real  0m0.03s

# Slow — blocks for 4 seconds
time curl -s localhost:8000/sync-task
# {"status":"done","blocked_for_ms":"4001"}
# real  0m4.02s
```

Now the part that actually stings. **Fire the slow endpoint, and while it's running,
try the health check from another terminal:**

```bash
# Terminal A
curl -s localhost:8000/sync-task &
# Terminal B — immediately after
time curl -s localhost:8000/health
```

Because `sync_task` is a plain `def` doing a blocking `time.sleep`, it ties up a worker
thread. Under load, requests that should take 30 ms start queueing behind 4-second
tasks. One slow operation, and your *whole API* feels slow. That's the problem the
next 59 days exist to solve.

> 📦 **Full runnable code:** `github.com/{{user}}/async-jobs` → tag `day-01`
> Clone, `git checkout day-01`, and follow the README to run it.

---

## 🏛️ Think Like an Architect

The instinct after feeling this pain is "make it async — slap `async def` on it and
`await` something." That helps with I/O-bound waiting, but it is **not** the same as
backgrounding the work, and conflating the two will burn you later.

| Approach | Wins when… | Pays the cost in… |
|---|---|---|
| Inline sync (`def` + blocking call) | The work is genuinely fast (<50 ms) | Throughput — one slow call stalls a worker |
| Inline async (`async def` + `await`) | I/O-bound and the user needs the result now | Still couples request lifetime to the work; a crash mid-request loses it |
| Background job (where we're headed) | Slow, retryable, or fire-and-forget work | Complexity — you now own a queue, workers, and state |

The honest take: **async makes waiting cheaper; it doesn't make the work disappear from
the request.** If the user doesn't need the result to continue, no amount of `await`
is the right tool — the work needs to *leave* the request entirely. That's a queue.
We'll spend Day 2 making sure you actually understand async (because we'll lean on it
hard), and Day 3 reaching for FastAPI's built-in `BackgroundTasks` as a first,
deliberately-insufficient attempt at the kitchen.

---

## 🚀 Production Ready

Notice the slow endpoint is a sync `def`. FastAPI runs sync routes in a bounded thread
pool (default ~40 threads via AnyIO). That pool is a real, finite resource: 40
concurrent 4-second tasks and request 41 waits in line. In production this shows up as
mysterious tail-latency spikes that have nothing to do with your "fast" endpoints. The
first metric worth watching on any FastAPI service is **how long requests spend waiting
to even start** — not just how long they run.

---

## 🔨 Daily Coding Constraint

**Build:**
> Scaffold a FastAPI app with a fast `/health` endpoint and a deliberately slow
> `/sync-task` route that blocks for 4 seconds. Then demonstrate the blocking by
> hitting `/health` *while* `/sync-task` is running and observing the delay.

**Prove it works:**
- [ ] `time curl /health` returns in well under 100 ms on its own
- [ ] `time curl /sync-task` takes ~4 seconds
- [ ] `/health` is measurably slowed when fired during several concurrent `/sync-task`
      calls (try 5+ at once to exhaust the thread pool faster)

**Stretch (optional):**
> Add `?n=` to `/sync-task` to control the sleep duration, then write a tiny script
> that fires 50 requests at once and plots (or just prints) the response-time spread.
> Keep the numbers — we'll compare against them once the work moves to the background.

---

## Tomorrow

Before we can move work out of the request, we need to actually understand the
machinery everyone hand-waves about: the event loop, coroutines, and what "concurrent
but not parallel" really means. **Day 2: Async Python from first principles** — and
we'll race three tasks to prove it.

---

_New lesson daily — free through Day 10, then paid. If this helped, subscribe and share
with someone who's ever copy-pasted a Celery config without knowing why it works._
