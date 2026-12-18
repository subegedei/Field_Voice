"""Offline mock benchmarks. No AI model, remote service, or physical audio."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path
from uuid import uuid4

import psutil

from fieldvoice.bootstrap import build_pipeline
from fieldvoice.core.settings import DeviceConfig, load_settings
from fieldvoice.monitoring.metrics import summarize


async def scenario(
    name: str, count: int, device_count: int, managers: int, root: Path, timed: bool = False
) -> dict:
    settings = load_settings(mode="full_mock")
    settings.simulation.playback_mode = "timed" if timed else "instant"
    settings.simulation.delay_seconds = 0
    settings.simulation.tone_seconds = 0.025
    settings.devices = [
        DeviceConfig(device_id=f"speaker_{i:02d}", language=["vi", "th", "ne"][i % 3])
        for i in range(device_count)
    ]
    settings.queue.max_input_size = max(count, 100)
    settings.queue.max_output_size = max(count, 30)
    pipeline = build_pipeline(settings, root / f"{name}_{uuid4().hex[:8]}")
    accepted = []
    process = psutil.Process()
    memory = [process.memory_info().rss]
    sampling = True

    async def sample() -> None:
        while sampling:
            memory.append(process.memory_info().rss)
            await asyncio.sleep(0.02)

    async def manager(index: int) -> None:
        for n in range(index, count, managers):
            accepted.append(
                await pipeline.submit(text=f"MOCK instruction {n}", manager_id=f"manager_{index}")
            )
            await asyncio.sleep(0)

    await pipeline.start()
    sampler = asyncio.create_task(sample())
    started = time.perf_counter()
    try:
        await asyncio.gather(*(manager(index) for index in range(managers)))
        await pipeline.wait_idle(120)
    finally:
        await pipeline.close()
        sampling = False
        await sampler
    result = summarize(
        pipeline.session,
        accepted,
        pipeline.queue_high_water,
        sum(not task.done() for task in pipeline.tasks),
    )
    result.update(
        scenario=name,
        devices=device_count,
        managers=managers,
        playback="timed" if timed else "instant",
        wall_seconds=time.perf_counter() - started,
        peak_observed_rss_mb=max(memory) / 1024**2,
        session_path=str(pipeline.session),
    )
    if result["completed"] != count or any(
        result[key]
        for key in (
            "input_loss",
            "sequence_duplicates",
            "order_violations",
            "same_device_overlaps",
            "wrong_language_or_missing_files",
            "unfinished_workers",
        )
    ):
        raise RuntimeError(f"Mock benchmark integrity check failed: {result}")
    (pipeline.session / "metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


async def run(root: Path) -> list[dict]:
    results = []
    for name, count, devices, managers, timed in [
        ("A", 10, 3, 1, False),
        ("B", 100, 3, 1, False),
        ("C", 100, 30, 1, False),
        ("D", 100, 30, 3, False),
        ("TIMED", 10, 3, 1, True),
    ]:
        result = await scenario(name, count, devices, managers, root, timed)
        results.append(result)
        print(json.dumps(result, ensure_ascii=False))
    (root / "benchmark.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("outputs/benchmark"))
    args = parser.parse_args()
    asyncio.run(run(args.output))
