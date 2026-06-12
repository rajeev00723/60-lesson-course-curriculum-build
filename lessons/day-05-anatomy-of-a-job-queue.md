# Day 5: Anatomy of a Job Queue

> **Module 1 — Foundations: Async, FastAPI & Why Queues Exist** · Lesson 5 of 60
> _Four moving parts and one lifecycle. Learn them once, recognize them in every queue you'll ever touch._

<!-- SUBSTACK SETTINGS
Subtitle: Producer, broker, worker, result backend — and the life of a job
Access: Free
Repo branch/tag: day-05
Estimated read: 9 min · Estimated build: 25 min
-->

---

## Where we are

By now you've felt the pain of slow inline work (Day 1), understood the async machinery
we'll lean on (Day 2), met FastAPI's `BackgroundTasks` (Day 3), and watched it lose
work the instant the process died (Day 4). `BackgroundTasks` failed because it had no
*structure* — no durable record of what was supposed to happen, no one whose job is to
make it happen, no way to ask "is it done yet?"

Today we name that structure. **Every job queue — Celery, RQ, SQS, your future
hand-built one — is the same four parts and one lifecycle.** Learn the anatomy now and
the rest of the course is just filling in details.

**By the end of today you'll be able to:**
- Name the four components of any job queue and what each is responsible for
- Trace a job through its full lifecycle of states
- Diagram the system we're about to build and define the `Job` state machine

---

## The concept

A job queue is a system for moving work **across a boundary in time and space**: from
the thing that *wants* work done to the thing that *does* it, decoupled so that neither
has to wait for the other. Strip away every library's branding and you find the same
four roles.

![diagram](images/day-05-four-components.png)

<!-- SUBSTACK: upload images/day-05-four-components.png here. Mermaid source below is for the GitHub repo only — Substack does not render it. -->

```mermaid
flowchart LR
    P["① Producer<br/><small>your API</small>"]
    B[("② Broker<br/><small>the queue</small>")]
    W["③ Worker<br/><small>does the work</small>"]
    R[("④ Result backend<br/><small>stores outcomes</small>")]

    P -->|"enqueue job"| B
    B -->|"deliver job"| W
    W -->|"store result / status"| R
    P -.->|"poll for result"| R

    style P fill:#e3f2fd
    style B fill:#fff3e0
    style W fill:#e8f5e9
    style R fill:#f3e5f5
```

**① The Producer** wants work done but won't do it itself. In our system, this is the
FastAPI endpoint. It creates a job, hands it off, and immediately returns to the
caller. It does *not* wait for the work to finish — that's the entire point.

**② The Broker** is the middle-man that holds jobs until a worker is ready. It's the
counter where orders pile up. Its one critical promise: **don't lose the job between
"producer handed it over" and "worker picked it up."** How well it keeps that promise
(in-memory? durable? acknowledged?) is what separates a toy from production — and it's
what Module 2 is entirely about.

**③ The Worker** is a separate process whose whole life is: ask the broker for a job,
do it, report what happened, repeat. There can be one worker or a thousand. They don't
know about each other; they just compete for jobs off the same broker. That
independence is what makes the system scale horizontally.

**④ The Result backend** stores outcomes and status so the producer (or a user) can
later ask "did job `abc123` succeed, and what did it return?" Not every system needs
one — fire-and-forget jobs skip it — but ours does, because we want a queryable
`GET /jobs/{id}`.

The deep insight: **these four are roles, not necessarily four separate technologies.**
Redis can be both broker and result backend. Postgres can be all four if you're small.
Celery splits broker and result backend by default. Knowing the *roles* lets you read
any queue system and immediately ask the right question: who's the broker here, and how
durable is it?

### The life of a job

A job isn't a static thing that's either "done" or "not done" — it moves through a
sequence of **states**, and every interesting feature in this course is really about a
transition between two of them. Here's the lifecycle we'll implement:

![diagram](images/day-05-job-lifecycle.png)

<!-- SUBSTACK: upload images/day-05-job-lifecycle.png here. Mermaid source below is for the GitHub repo only — Substack does not render it. -->

```mermaid
stateDiagram-v2
    [*] --> pending: producer enqueues
    pending --> running: worker claims it
    running --> succeeded: work completed
    running --> failed: raised an error
    failed --> pending: retry (Module 3)
    failed --> dead_letter: retries exhausted
    succeeded --> [*]
    dead_letter --> [*]

    note right of pending
        Durable from the start —
        survives a crash
    end note
    note right of running
        The danger zone:
        what if the worker dies here?
    end note
```

Read that diagram as a map of the whole course:

- `pending → running` is where **delivery guarantees** live (Day 11). Did exactly one
  worker claim it?
- The `running` state is where **idempotency** and **visibility timeouts** live (Days
  13–14). If a worker dies mid-job, who notices, and is it safe to run again?
- `failed → pending` is **retries with backoff** (Day 22).
- `failed → dead_letter` is the **dead-letter queue** (Day 23) — where jobs go to be
  inspected by a human instead of retried forever.

Every box and arrow you see here becomes a lesson. Today we just need the map.

---

## The code

Let's express the anatomy in code — not the full system yet, but the vocabulary. First,
the job states as an enum, so the lifecycle is something the type system understands:

```python
# models.py
from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone


class JobStatus(str, enum.Enum):
    PENDING = "pending"       # enqueued, waiting for a worker
    RUNNING = "running"       # a worker has claimed it
    SUCCEEDED = "succeeded"   # finished cleanly
    FAILED = "failed"         # raised — may retry
    DEAD_LETTER = "dead_letter"  # gave up; needs a human


# The legal transitions. Anything not listed here is a bug.
ALLOWED_TRANSITIONS: dict[JobStatus, set[JobStatus]] = {
    JobStatus.PENDING: {JobStatus.RUNNING},
    JobStatus.RUNNING: {JobStatus.SUCCEEDED, JobStatus.FAILED},
    JobStatus.FAILED: {JobStatus.PENDING, JobStatus.DEAD_LETTER},
    JobStatus.SUCCEEDED: set(),
    JobStatus.DEAD_LETTER: set(),
}


def can_transition(current: JobStatus, target: JobStatus) -> bool:
    """Guard state changes so the lifecycle can't be violated."""
    return target in ALLOWED_TRANSITIONS[current]
```

Encoding the state machine as data (not scattered `if` statements) pays off enormously
later — when two workers race to claim the same job, this is the guard that decides who
wins. We'll lean on it in Day 17.

Now a minimal sketch of the four roles talking to each other, in pure Python, so the
anatomy is concrete before we make any of it durable:

```python
# anatomy_sketch.py — illustrative, NOT production. We make this real over Module 1.
from __future__ import annotations

import queue  # in-memory broker stand-in for today only
from dataclasses import dataclass, field


@dataclass
class Job:
    id: str
    type: str
    payload: dict
    status: JobStatus = JobStatus.PENDING


# ② Broker (in-memory today; becomes Redis on Day 9)
broker: "queue.Queue[Job]" = queue.Queue()

# ④ Result backend (a dict today; becomes Postgres on Day 7)
results: dict[str, JobStatus] = {}


def producer(job_type: str, **payload) -> str:        # ① Producer
    job = Job(id=str(uuid.uuid4()), type=job_type, payload=payload)
    broker.put(job)                                    # enqueue — return immediately
    results[job.id] = JobStatus.PENDING
    return job.id


def worker() -> None:                                  # ③ Worker
    while True:
        job = broker.get()                             # claim next job
        results[job.id] = JobStatus.RUNNING
        try:
            print(f"processing {job.type}: {job.payload}")
            results[job.id] = JobStatus.SUCCEEDED
        except Exception:
            results[job.id] = JobStatus.FAILED
        finally:
            broker.task_done()
```

This sketch is everything wrong with a naive queue — in-memory broker that dies with
the process, no durability, no retries, no crash safety. **That's intentional.** Over
the next five lessons we replace each piece with a real one and you'll know exactly
*which problem* each replacement solves, because you can see the gap here.

> 📦 **Full runnable code:** `github.com/{{user}}/async-jobs` → tag `day-05`
> Includes the sketch above plus a runnable demo that submits jobs and drains them.

---

## 🏛️ Think Like an Architect

The first real architecture decision in any queue: **should one technology play
multiple roles, or should each role be its own system?**

| Choice | Wins when… | Pays the cost in… |
|---|---|---|
| One store for everything (e.g. just Postgres) | Small scale, low ops budget, you value one thing to back up | Throughput ceiling; the DB becomes the bottleneck and a single point of failure |
| Split roles (Redis broker + Postgres state) | You need broker speed *and* durable queryable history | Operational surface — two systems to run, monitor, and keep consistent |

Here's what I'd actually do, and what we do in this course: **start with the database as
the durable source of truth for job state (Day 7), add Redis as the fast broker
(Day 9), and keep them in their lanes.** Postgres answers "what is the state of every
job, forever" — it's the system of record. Redis answers "what should a worker do
next, right now" — it's the hot path. The mistake I see most often is using *only*
Redis and discovering, after a crash, that your entire job history evaporated because
someone treated a cache as a database. Durable state first, fast broker second.

---

## 🚀 Production Ready

The single most important property to design in from line one is that **a job is
durable the instant the producer accepts it — before any worker touches it.** If your
`POST /jobs` returns `201` but the job only lives in memory or an unacknowledged broker
message, then a crash in that window silently swallows work the user believes you
accepted. The contract to enforce everywhere: *we never acknowledge a job we haven't
durably recorded.* Every reliability feature in Modules 2 and 3 is built on top of that
one promise.

---

## 🔨 Daily Coding Constraint

**Build:**
> Diagram the full system you're going to build (the four components) and define the
> `Job` lifecycle as an explicit state machine in code — an enum of states plus a
> table of allowed transitions and a `can_transition()` guard.

**Prove it works:**
- [ ] Your diagram labels all four roles: producer, broker, worker, result backend
- [ ] `JobStatus` enumerates every state from `pending` to `dead_letter`
- [ ] `can_transition(PENDING, RUNNING)` is `True`; `can_transition(SUCCEEDED, RUNNING)`
      is `False`
- [ ] You can articulate, in one sentence each, what problem the broker and the result
      backend solve

**Stretch (optional):**
> Write a tiny property test that asserts no state can transition to itself and that
> `succeeded` and `dead_letter` are terminal (no outgoing transitions). These
> invariants will catch real bugs once concurrency enters the picture.

---

## Tomorrow

We have the vocabulary; now we give a job a real shape. **Day 6: The Job model** — id,
type, payload, status, timestamps, attempts — as a Pydantic model and a SQLModel table,
the thing every other lesson reads from and writes to.

---

_New lesson daily — free through Day 10, then paid. If this helped, subscribe and share
with someone who's ever copy-pasted a Celery config without knowing why it works._
