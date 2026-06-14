"""
Day 2 — Async Python From First Principles
Constraint: Run three asyncio.sleep tasks concurrently and time it vs sequential.

Usage:
    python async_demo.py

Expected output shows ~3x speedup:
    Sequential: ~6.00s
    Concurrent: ~2.00s
"""

import asyncio
import time


# ─────────────────────────────────────────────────────────────────────────────
# The coroutine
# ─────────────────────────────────────────────────────────────────────────────

async def task(name: str, seconds: int) -> str:
    """
    A coroutine that simulates slow I/O work (a database query, an API call,
    a file read — anything that involves waiting on something external).

    The critical line is `await asyncio.sleep(seconds)`:

    - `asyncio.sleep` is an *awaitable* — it tells the event loop "I'm done
      for now; resume me in `seconds` seconds".
    - While this coroutine is sleeping, the event loop is free to run any other
      coroutine that is READY.
    - Compare to `time.sleep(seconds)` which BLOCKS the thread — the event loop
      itself freezes and nothing else can run.

    This distinction is the whole point of Day 2.
    """
    print(f"  [{name}] starting — will wait {seconds}s")

    # ✓ Correct: yields to the event loop during the pause
    await asyncio.sleep(seconds)

    # ✗ Wrong (don't do this): blocks the entire event loop
    # time.sleep(seconds)

    print(f"  [{name}] done")
    return f"{name} finished after {seconds}s"


# ─────────────────────────────────────────────────────────────────────────────
# Sequential: await each task one by one
# ─────────────────────────────────────────────────────────────────────────────

async def run_sequential() -> list[str]:
    """
    Await each coroutine in turn.

    Execution timeline:
        0s ─── Alpha starts
        2s ─── Alpha done  │  Beta starts
        4s ─── Beta done   │  Gamma starts
        6s ─── Gamma done

    Total: 2 + 2 + 2 = 6 seconds.

    This is correct and readable — but wastes time. While Alpha is sleeping,
    Beta and Gamma sit idle, not even started.
    """
    results = []
    results.append(await task("Alpha", 2))
    results.append(await task("Beta",  2))
    results.append(await task("Gamma", 2))
    return results


# ─────────────────────────────────────────────────────────────────────────────
# Concurrent: launch all three at once with asyncio.gather()
# ─────────────────────────────────────────────────────────────────────────────

async def run_concurrent() -> list[str]:
    """
    Use asyncio.gather() to schedule all three coroutines simultaneously.

    asyncio.gather() does three things:
        1. Wraps each coroutine in a Task and schedules it on the event loop
        2. Suspends run_concurrent() itself until ALL tasks are done
        3. Returns a list of results in the same order as the inputs

    Execution timeline:
        0s ─── Alpha, Beta, Gamma all start almost simultaneously
        0s ─── All three hit `await asyncio.sleep(2)` and suspend
        2s ─── All three are resumed (their sleep expired)
        2s ─── Done

    Total: ~2 seconds — the duration of the LONGEST task (max, not sum).

    The event loop wasn't idle during those 2 seconds. It was checking
    every ~ms whether any task's timer had expired. When all three expired
    at ~2s, it resumed all three in quick succession.
    """
    results = await asyncio.gather(
        task("Alpha", 2),
        task("Beta",  2),
        task("Gamma", 2),
    )
    return list(results)


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

async def main() -> None:
    """
    Entry coroutine. Called by asyncio.run() below.

    asyncio.run(main()) does:
        1. Creates a new event loop
        2. Runs main() as the first (and initially only) coroutine
        3. Drives the loop until main() completes
        4. Closes the loop and cleans up

    You can only call asyncio.run() from synchronous code (the script entry
    point). Inside an async function you're already inside a loop — don't
    nest asyncio.run() calls.
    """

    # ── Sequential ────────────────────────────────────────────────────────────
    print("\n━━━  Sequential run  ━━━")
    t0 = time.perf_counter()
    sequential_results = await run_sequential()
    sequential_elapsed = time.perf_counter() - t0
    print(f"  ⏱  Sequential total: {sequential_elapsed:.2f}s\n")

    # ── Concurrent ────────────────────────────────────────────────────────────
    print("━━━  Concurrent run  ━━━")
    t0 = time.perf_counter()
    concurrent_results = await run_concurrent()
    concurrent_elapsed = time.perf_counter() - t0
    print(f"  ⏱  Concurrent total: {concurrent_elapsed:.2f}s\n")

    # ── Summary ───────────────────────────────────────────────────────────────
    speedup = sequential_elapsed / concurrent_elapsed
    print("━━━  Summary  ━━━")
    print(f"  Sequential : {sequential_elapsed:.2f}s")
    print(f"  Concurrent : {concurrent_elapsed:.2f}s")
    print(f"  Speedup    : {speedup:.1f}x faster")
    print(f"  (With 3 equal-duration tasks, expect ≈ 3.0x)\n")


if __name__ == "__main__":
    asyncio.run(main())
