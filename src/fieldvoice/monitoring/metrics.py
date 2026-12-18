from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from fieldvoice.core.models import Instruction, Status


def summarize(
    session: Path,
    instructions: list[Instruction],
    queue_high_water: dict,
    unfinished_workers: int = 0,
) -> dict:
    events = [
        json.loads(line)
        for line in (session / "event_log.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    intervals: dict[str, list[tuple]] = defaultdict(list)
    starts = {}
    for e in events:
        key = (e["device_id"], e["sequence_id"])
        if e["event_type"] == "playback_started":
            starts[key] = e["monotonic"]
        if e["event_type"] == "playback_completed" and key in starts:
            intervals[e["device_id"]].append((e["sequence_id"], starts[key], e["monotonic"]))
    overlap = sum(
        a[2] > b[1] for rows in intervals.values() for a, b in zip(rows, rows[1:], strict=False)
    )
    order = sum(
        a[0] > b[0] for rows in intervals.values() for a, b in zip(rows, rows[1:], strict=False)
    )
    durations = [
        (i.completed_at - i.accepted_at) * 1000 for i in instructions if i.completed_at is not None
    ]
    wrong_language = 0
    for item in instructions:
        for playback in item.playbacks.values():
            if playback.status == Status.COMPLETED:
                path = (
                    session / playback.device_id / f"{item.sequence_id:06d}_{playback.language}.wav"
                )
                wrong_language += not path.is_file() if path.parent.exists() else 0
    finished = sum(i.status == Status.COMPLETED for i in instructions)

    def distribution(values: list[float]) -> dict:
        return {
            "count": len(values),
            "mean": float(np.mean(values)) if values else 0,
            "median": float(np.median(values)) if values else 0,
            "p95": float(np.percentile(values, 95)) if values else 0,
            "max": max(values, default=0),
        }

    stage_events = {
        "input_queue": "input_processing_started",
        "stt": "stt_completed",
        "noise_reduction": "noise_reduction_completed",
        "correction": "correction_completed",
        "translation": "translation_completed",
        "tts": "tts_completed",
        "reorder": "reorder_buffer_released",
        "output_queue": "playback_started",
        "playback": "playback_completed",
    }
    stage_metrics = {
        stage: distribution(
            [
                e["duration_ms"]
                for e in events
                if e["event_type"] == event and e.get("duration_ms") is not None
            ]
        )
        for stage, event in stage_events.items()
    }
    stage_metrics["input_end_to_playback_start"] = distribution(
        [e["end_to_start_ms"] for e in events if "end_to_start_ms" in e]
    )
    failures = {}
    for language in {lang for item in instructions for lang in item.languages}:
        results = [item.languages[language] for item in instructions if language in item.languages]
        failures[language] = sum(r.status != Status.COMPLETED for r in results) / len(results)
    metrics = {
        "mode": "mock" if any(e.get("mock") for e in events) else "real_provider",
        "accepted": len(instructions),
        "completed": finished,
        "success_rate": finished / len(instructions) if instructions else 0,
        "input_loss": sum(i.completed_at is None for i in instructions),
        "sequence_duplicates": len(instructions) - len({i.sequence_id for i in instructions}),
        "order_violations": order,
        "same_device_overlaps": overlap,
        "wrong_language_or_missing_files": wrong_language,
        "queue_high_water": queue_high_water,
        "unfinished_workers": unfinished_workers,
        "latency_ms": distribution(durations),
        "stage_latency_ms": stage_metrics,
        "language_failure_rate": failures,
    }
    (session / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return metrics
