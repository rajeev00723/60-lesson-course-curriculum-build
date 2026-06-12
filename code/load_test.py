"""Day 1 stretch goal: fire many requests at once and see the response-time spread.

This exhausts FastAPI's sync thread pool so you can watch tail latency explode —
the exact pain a job queue exists to fix. Keep the numbers it prints; we'll compare
against them once the slow work moves to a background worker.

Usage (with the server running in another terminal):
    python load_test.py                 # 50 requests to /sync-task?n=2
    python load_test.py --count 100 --n 1 --path /sync-task
    python load_test.py --path /health  # baseline: the fast endpoint under load
"""

from __future__ import annotations

import argparse
import asyncio
import statistics
import time

import httpx


async def hit(client: httpx.AsyncClient, url: str) -> float:
    start = time.perf_counter()
    await client.get(url, timeout=60.0)
    return (time.perf_counter() - start) * 1000  # ms


async def main() -> None:
    parser = argparse.ArgumentParser(description="Fire concurrent requests and report latency.")
    parser.add_argument("--base", default="http://localhost:8000")
    parser.add_argument("--path", default="/sync-task")
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--n", type=int, default=2, help="seconds the slow task sleeps")
    args = parser.parse_args()

    url = f"{args.base}{args.path}"
    if args.path == "/sync-task":
        url += f"?n={args.n}"

    print(f"Firing {args.count} concurrent requests at {url} ...")
    wall_start = time.perf_counter()
    async with httpx.AsyncClient() as client:
        timings = await asyncio.gather(*(hit(client, url) for _ in range(args.count)))
    wall = time.perf_counter() - wall_start

    timings.sort()
    p50 = statistics.median(timings)
    p95 = timings[int(len(timings) * 0.95) - 1]
    print(f"\nResults for {args.count} requests:")
    print(f"  wall clock total : {wall:6.2f} s   (if these ran truly in parallel, ~{args.n}s)")
    print(f"  fastest          : {min(timings):7.0f} ms")
    print(f"  median (p50)     : {p50:7.0f} ms")
    print(f"  p95              : {p95:7.0f} ms")
    print(f"  slowest          : {max(timings):7.0f} ms")
    print("\nThe gap between fastest and slowest is the queueing you just caused.")


if __name__ == "__main__":
    asyncio.run(main())
