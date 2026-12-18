"""Bounded repeated mock lifecycle checks. No hardware, API, model or recording."""

from __future__ import annotations

import argparse
import asyncio
import json
import threading
import time
from pathlib import Path

import psutil
from benchmark import scenario

from fieldvoice.bootstrap import build_pipeline
from fieldvoice.core.models import Status
from fieldvoice.core.settings import load_settings


async def fault_recovery(root: Path) -> bool:
    settings = load_settings(mode="full_mock")
    settings.simulation.playback_mode = "instant"
    pipeline = build_pipeline(settings, root)
    try:
        await pipeline.start()
        pipeline.translator.fail_languages = {"th"}
        failed = await pipeline.submit(text="안전모를 착용해 주세요.")
        await pipeline.wait_idle(10)
        pipeline.translator.fail_languages = set()
        recovered = await pipeline.submit(text="안전모를 착용해 주세요.")
        await pipeline.wait_idle(10)
        if failed.status != Status.PARTIALLY_FAILED or recovered.status != Status.COMPLETED:
            raise RuntimeError("Mock failure/recovery contract failed")
    finally:
        await pipeline.close(drain=False)
    if any(not task.done() for task in pipeline.tasks):
        raise RuntimeError("Pipeline tasks remained after fault recovery")
    return True


async def run(root: Path, rounds: int, count: int, devices: int) -> dict:
    if not (1 <= rounds <= 50 and 1 <= count <= 100 and 3 <= devices <= 30):
        raise ValueError("Limits: rounds 1..50, count 1..100, devices 3..30")
    await asyncio.to_thread(root.mkdir, parents=True, exist_ok=False)
    process = psutil.Process()
    initial_rss = process.memory_info().rss
    started = time.perf_counter()
    results = []
    failure = None
    try:
        for index in range(rounds):
            result = await asyncio.wait_for(
                scenario(f"cycle_{index:02d}", count, devices, 3, root), 30
            )
            recovered = await asyncio.wait_for(fault_recovery(root / f"fault_{index:02d}"), 30)
            log_workers = sum(t.name == "fieldvoice-event-log" for t in threading.enumerate())
            if log_workers:
                raise RuntimeError("Event log worker remained after close")
            results.append(
                {
                    "round": index + 1,
                    "accepted": result["accepted"],
                    "completed": result["completed"],
                    "unfinished_workers": result["unfinished_workers"],
                    "event_log_workers_after_close": log_workers,
                    "fault_recovery_passed": recovered,
                    "rss_bytes": process.memory_info().rss,
                    "threads": process.num_threads(),
                }
            )
            print(f"Mock lifecycle {index + 1}/{rounds}: PASS", flush=True)
    except Exception as exc:
        failure = type(exc).__name__
    report = {
        "passed": failure is None and len(results) == rounds,
        "mode": "full_mock",
        "rounds_requested": rounds,
        "rounds_completed": len(results),
        "instructions_per_round": count,
        "devices": devices,
        "managers": 3,
        "wall_seconds": time.perf_counter() - started,
        "failure_class": failure,
        "initial_rss_bytes": initial_rss,
        "observations": results,
        "hardware_used": False,
        "remote_requests": 0,
        "not_verified": [
            "multi-hour endurance",
            "native AI memory behavior",
            "Bluetooth",
            "absence of every kind of memory leak",
        ],
    }
    (root / "soak.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rounds", type=int, default=20)
    parser.add_argument("--count", type=int, default=25)
    parser.add_argument("--devices", type=int, default=12)
    args = parser.parse_args()
    report = asyncio.run(run(args.output, args.rounds, args.count, args.devices))
    raise SystemExit(0 if report["passed"] else 1)
