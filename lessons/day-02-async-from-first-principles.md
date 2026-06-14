# Day 2: Async Python From First Principles

<!-- SUBSTACK SETTINGS
Title: Day 2: Async Python From First Principles
Subtitle: The event loop, coroutines, and what "concurrent but not parallel" actually means — with a timing proof.
Section: Background Jobs in Python (60-Day Course)
Tags: python, async, asyncio, concurrency, programming
-->

> **Series recap:** In Day 1 you felt the pain of blocking work inside a FastAPI handler — one slow task froze the entire worker. Today you learn *why* that happened at the Python level, and meet the mechanism that solves it: the event loop.

---

## What you'll understand by the end

- What a coroutine is and how `async def` / `await` work mechanically
- What the event loop actually does (it's simpler than it sounds)
- The precise meaning of "concurrent but not parallel"
- Why `asyncio.sleep` is fast and `time.sleep` is a disaster
- **Proof:** three 2-second tasks that finish in ~2 seconds total, not 6

---

## The problem Python has with waiting

Before async existed, every Python function ran from first line to last line without interruption. If line 3 said "wait 2 seconds", the entire thread sat idle — doing nothing — for those 2 seconds.

That's fine for a script. It's fatal for a server.

A server handles many clients. If one client asks for something slow (a database query, an API call, a file read), the server shouldn't freeze everyone else while it waits. It should *pause that one task* and handle other clients, then *come back* when the slow thing is done.

That is exactly what `asyncio` does. But to understand *how*, you need to understand coroutines first.

---

## Coroutines: functions you can pause

A normal function runs to completion. You call it, it runs, it returns.

```python
def greet(name):
    print(f"Hello, {name}")   # runs
    return "done"              # returns — function is gone forever
```

A **coroutine** is a function that can *suspend itself in the middle*, hand control back to the caller, and later be *resumed* from exactly where it left off.

```python
async def greet(name):
    print(f"Hello, {name}")
    await asyncio.sleep(1)    # <-- suspends HERE, hands control back
    print(f"Goodbye, {name}") # resumes HERE when the sleep is done
```

The `async def` keyword turns a function into a coroutine *definition*. Calling it doesn't run the body — it returns a **coroutine object**:

```python
coro = greet("Alice")   # nothing printed yet — just a coroutine object
```

That coroutine object is inert until something *drives* it. That something is the event loop.

---

## The event loop: a single-threaded scheduler

The event loop is a `while True` loop that manages a list of coroutines. Its logic is roughly:

```
while tasks_exist:
    for each task that is READY (not waiting):
        run it until it hits an `await`
    for each task that is WAITING:
        check if its awaited thing is done
        if yes, mark it READY
```

That's it. One thread. One loop. It cycles through tasks, runs each one a little bit, then moves on.

The key insight: **a coroutine gives up control voluntarily**. The moment it hits `await`, it tells the event loop "I'm pausing, go run someone else." No task can be forcibly interrupted mid-line — it must cooperate by using `await`.

This is why Python async is called **cooperative multitasking**.

![Event Loop Diagram](../images/day-02-event-loop.png)

<!-- MERMAID SOURCE — delete this block before pasting into Substack; upload the PNG above instead -->
```mermaid
sequenceDiagram
    participant EL as Event Loop
    participant T1 as Task A
    participant T2 as Task B
    participant T3 as Task C

    EL->>T1: run
    T1->>EL: await sleep(2) — suspending
    EL->>T2: run
    T2->>EL: await sleep(2) — suspending
    EL->>T3: run
    T3->>EL: await sleep(2) — suspending
    Note over EL: ~2 seconds pass
    EL->>T1: resume
    T1->>EL: done
    EL->>T2: resume
    T2->>EL: done
    EL->>T3: resume
    T3->>EL: done
```

All three tasks started almost simultaneously. All three suspended. Two seconds later, all three finished. Total elapsed: ~2 seconds. Not 6.

---

## `await`: the suspension keyword

`await` can only appear inside `async def` functions. It tells the event loop two things:

1. "I'm pausing right here."
2. "Resume me when *this thing* is done."

What can you `await`? Any **awaitable** — an object that implements `__await__`. In practice this means:

| What you write | What it is |
|---|---|
| `await asyncio.sleep(2)` | pause for 2 seconds, yield to event loop |
| `await aiohttp.get(url)` | pause until HTTP response arrives |
| `await db.fetch(query)` | pause until database row arrives |
| `await asyncio.gather(...)` | pause until all sub-tasks finish |

Notice: **regular `time.sleep` is not in this list**. It blocks the thread. If you call `time.sleep(2)` inside a coroutine, the event loop itself freezes for those 2 seconds. Every other task is stuck. This is the single most common async bug.

```python
# ❌ WRONG — blocks the entire event loop
async def bad_task():
    time.sleep(2)   # entire loop frozen

# ✓ CORRECT — yields to the event loop
async def good_task():
    await asyncio.sleep(2)  # other tasks run during this pause
```

---

## Concurrent but not parallel

**Parallel** means multiple things literally executing at the same time, on multiple CPU cores simultaneously.

**Concurrent** means multiple things are *in progress* at the same time, but only one is *executing* at any given instant.

Python `asyncio` is concurrent, not parallel.

![Concurrent vs Parallel Diagram](../images/day-02-concurrent-vs-parallel.png)

<!-- MERMAID SOURCE — delete this block before pasting into Substack; upload the PNG above instead -->
```mermaid
gantt
    title Concurrent (asyncio) — 1 thread, interleaved
    dateFormat  X
    axisFormat  %s s

    section Task A
    Running      :a1, 0, 1
    Waiting      :a2, 1, 3
    Resumed      :a3, 3, 4

    section Task B
    Waiting      :b1, 0, 1
    Running      :b2, 1, 2
    Waiting      :b3, 2, 3
    Resumed      :b4, 3, 4

    section Task C
    Waiting      :c1, 0, 2
    Running      :c2, 2, 3
    Waiting      :c3, 3, 4
    Resumed      :c4, 4, 5
```

Everything runs on one thread. While Task A is `await`ing a sleep, Task B runs. While Task B sleeps, Task C runs. Nobody blocks anyone else — because the *waiting* is the magic: waiting releases the thread.

**When is this useful?** Whenever your tasks spend most of their time *waiting on I/O* — network calls, database queries, file reads. These are called **I/O-bound** tasks. Asyncio shines here.

**When is this not useful?** CPU-bound tasks — image processing, hashing, number crunching. These never yield to the event loop because they're always computing. For those, you need multiprocessing (multiple cores) or a thread pool.

> Background jobs are almost always I/O-bound — "send an email", "write to a database", "call a third-party API". That's exactly why `asyncio` is the foundation of modern Python web frameworks and task queues.

---

## The constraint: three tasks, timed

Now let's prove everything above with running code.

**The script does two things:**

1. Runs three 2-second tasks **sequentially** — they run one after another: 2 + 2 + 2 = ~6 seconds
2. Runs the same three tasks **concurrently** — all three pause at once, the event loop waits once: ~2 seconds

```python
# async_demo.py
"""
Day 2 constraint: run three asyncio.sleep tasks concurrently and time it vs sequential.

Expected output:
  Sequential: ~6.0 seconds
  Concurrent: ~2.0 seconds
"""

import asyncio
import time


async def task(name: str, seconds: int) -> str:
    """
    A coroutine that simulates slow I/O work.

    asyncio.sleep releases the event loop for `seconds` seconds.
    During that pause, other coroutines can run.
    """
    print(f"  [{name}] starting — will wait {seconds}s")
    await asyncio.sleep(seconds)
    print(f"  [{name}] done")
    return f"{name} finished after {seconds}s"


# ── Sequential run ─────────────────────────────────────────────────────────────

async def run_sequential():
    """
    Await each task one at a time.
    Total time = sum of all sleep durations.
    """
    results = []
    results.append(await task("Alpha", 2))
    results.append(await task("Beta",  2))
    results.append(await task("Gamma", 2))
    return results


# ── Concurrent run ─────────────────────────────────────────────────────────────

async def run_concurrent():
    """
    Use asyncio.gather() to launch all three tasks at once.

    gather() schedules all coroutines on the event loop simultaneously.
    They all hit asyncio.sleep almost immediately, all yield to the loop,
    and the loop waits just once — for the longest task.
    Total time ≈ max(sleep durations).
    """
    results = await asyncio.gather(
        task("Alpha", 2),
        task("Beta",  2),
        task("Gamma", 2),
    )
    return results


# ── Main ───────────────────────────────────────────────────────────────────────

async def main():
    print("\n━━━  Sequential run  ━━━")
    t0 = time.perf_counter()
    await run_sequential()
    sequential_time = time.perf_counter() - t0
    print(f"  ⏱  Sequential: {sequential_time:.2f}s\n")

    print("━━━  Concurrent run  ━━━")
    t0 = time.perf_counter()
    await run_concurrent()
    concurrent_time = time.perf_counter() - t0
    print(f"  ⏱  Concurrent: {concurrent_time:.2f}s\n")

    print(f"  Speedup: {sequential_time / concurrent_time:.1f}x faster")
    print(f"  (Expected: ~3.0x — tasks = 3, all equal duration)\n")


if __name__ == "__main__":
    asyncio.run(main())
```

Run it:

```bash
python async_demo.py
```

Expected output:

```
━━━  Sequential run  ━━━
  [Alpha] starting — will wait 2s
  [Alpha] done
  [Beta] starting — will wait 2s
  [Beta] done
  [Gamma] starting — will wait 2s
  [Gamma] done
  ⏱  Sequential: 6.00s

━━━  Concurrent run  ━━━
  [Alpha] starting — will wait 2s
  [Beta] starting — will wait 2s
  [Gamma] starting — will wait 2s
  [Alpha] done
  [Beta] done
  [Gamma] done
  ⏱  Concurrent: 2.00s

  Speedup: 3.0x faster
  (Expected: ~3.0x — tasks = 3, all equal duration)
```

Watch the output carefully. In the sequential run, each task starts only after the previous one finishes. In the concurrent run, all three tasks *start immediately* — they all print "starting" before any of them prints "done". That's the event loop in action: all three hit `await asyncio.sleep`, all three suspend, and the loop waits just once.

---

## What `asyncio.run()` does

One line you'll write in every async script:

```python
asyncio.run(main())
```

This is the entry point. It:

1. Creates a new event loop
2. Runs `main()` as the first coroutine
3. Drives the loop until `main()` completes
4. Closes the loop and cleans up

You can only call `asyncio.run()` from synchronous code. Inside an async function, you're already inside an event loop — you don't create another one.

---

## What `asyncio.gather()` does

```python
results = await asyncio.gather(coro1, coro2, coro3)
```

`gather` takes N coroutines (or Tasks) and:

- Schedules all of them on the event loop immediately
- Returns a single awaitable that resolves when **all** of them are done
- Returns results as a list, in the same order as the inputs (even if tasks finish in a different order)

It's the simplest tool for "run these things concurrently and wait for all of them."

---

## Connecting back to Day 1

In Day 1 you had a FastAPI endpoint that called `time.sleep(5)`. When a request came in, the worker thread sat idle for 5 seconds. Other requests had to queue.

Now you can see *exactly why*: `time.sleep` is a blocking call. It never yields to the event loop. The loop can't run other coroutines while it's sleeping.

If instead the slow work was `await asyncio.sleep(5)` — or better, `await some_real_async_operation()` — the event loop would be free to handle other incoming requests during those 5 seconds. That's the foundation of how FastAPI handles thousands of concurrent connections on a single worker.

Over the next few days we'll replace `time.sleep` with real background work and route it off the request path entirely. But understanding `await` and the event loop is what makes the rest make sense.

---

## Key vocabulary

| Term | Definition |
|---|---|
| **coroutine** | A function defined with `async def`; can be paused and resumed |
| **event loop** | The scheduler that drives coroutines; runs one at a time |
| **`await`** | Suspends the current coroutine and yields to the event loop |
| **`asyncio.gather()`** | Runs multiple coroutines concurrently; waits for all |
| **`asyncio.run()`** | Entry point — creates an event loop and runs one coroutine |
| **cooperative multitasking** | Each task voluntarily yields; no forced preemption |
| **I/O-bound** | Tasks that spend most time waiting on network/disk — ideal for asyncio |
| **CPU-bound** | Tasks that compute continuously — asyncio doesn't help; use multiprocessing |

---

## Stretch goal

Modify `async_demo.py` so each task has a **different** duration: Alpha=1s, Beta=3s, Gamma=2s.

Before running, predict: how long will the concurrent version take?

Then run it and verify. The answer reveals something important about `asyncio.gather()` — it waits for the **slowest** task, not the average.

---

## What's next — Day 3

You now understand `async/await` and the event loop. But there's still a problem: what if the background work takes 30 seconds, or fails halfway, or needs to be retried? Keeping all that inside a FastAPI route handler — even an async one — is fragile.

Day 3 introduces **FastAPI's `BackgroundTasks`**: a built-in mechanism to fire a task after the response is already sent. You'll return HTTP 202 immediately, and the work continues after the client has disconnected.

---

*Part of the 60-day "Background Jobs in Python" course. All code at [github.com/rajeev00723/60-lesson-course-curriculum-build](https://github.com/rajeev00723/60-lesson-course-curriculum-build) — tag `day-02`.*
