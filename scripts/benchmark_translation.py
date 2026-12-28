"""Measure the real three-language pipeline with a fixed public text fixture."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

import numpy as np
from openai import AsyncOpenAI

from fieldvoice.audio.virtual_output import VirtualAudioOutput
from fieldvoice.core.models import Status
from fieldvoice.core.settings import ROOT, Environment, load_settings
from fieldvoice.pipeline.orchestrator import Pipeline
from fieldvoice.stt.whisper_provider import WhisperProvider
from fieldvoice.translation.openai_provider import OpenAITranslationProvider
from fieldvoice.tts.edge_provider import EdgeTTSProvider
from fieldvoice.tts.laptop_provider import LaptopTTSProvider

PUBLIC_TEXT = "길이가 2미터인 자재 세 개를 오른쪽 선반에 놓고, 왼쪽 통로로 들어가지 마세요."
STAGES = ("translation", "tts", "playback_start")


def stats(values):
    return {
        "count": len(values),
        "median_ms": float(np.median(values)) if values else None,
        "p95_ms": float(np.percentile(values, 95)) if values else None,
    }


async def trial(pipeline, name, number):
    item = await pipeline.submit(text=PUBLIC_TEXT)
    await pipeline.wait_idle(timeout=125)
    languages = {}
    for playback in item.playbacks.values():
        lang = item.languages[playback.language]
        languages[playback.language] = {
            "translation": lang.translation_latency_ms if lang.translated_text else None,
            "tts": lang.tts_latency_ms if lang.audio_path else None,
            "playback_start": (playback.started_at - item.accepted_at) * 1000
            if playback.started_at is not None
            else None,
            "playback_status": str(playback.status),
            "translation_text": lang.translated_text,
            "error": lang.error_message or playback.error_message,
        }
    play_times = [
        r["playback_start"] for r in languages.values() if r["playback_start"] is not None
    ]
    return {
        "arm": name,
        "trial": number,
        "status": str(item.status),
        "languages": languages,
        "first_playback_ms": min(play_times, default=None),
        "provider_retries": sum(
            event["event_type"] == "provider_retry" and event["sequence_id"] == item.sequence_id
            for event in pipeline.log.events
        ),
    }


def summarize(trials, languages):
    return {
        "trials": len(trials),
        "completed": sum(row["status"] == Status.COMPLETED for row in trials),
        "provider_retries": sum(row["provider_retries"] for row in trials),
        "first_playback": stats(
            [row["first_playback_ms"] for row in trials if row["first_playback_ms"] is not None]
        ),
        "languages": {
            language: {
                stage: stats(
                    [
                        row["languages"][language][stage]
                        for row in trials
                        if row["languages"][language][stage] is not None
                    ]
                )
                for stage in STAGES
            }
            for language in languages
        },
    }


async def measure(args):
    env = Environment(_env_file=args.env_file)
    if not env.openai_api_key or not env.translation_model:
        raise SystemExit("Set the OpenAI key and translation model in the local environment.")
    settings = load_settings(ROOT / "config/laptop_virtual.yaml", mode="software_demo")
    settings.app.retain_content = False
    settings.simulation.playback_mode = "instant"
    args.output.mkdir(parents=True, exist_ok=False)
    profiles = {"baseline": None, args.effort: args.effort}
    rows = []
    stopped = False
    async with AsyncOpenAI(api_key=env.openai_api_key, max_retries=0) as client:
        edge = EdgeTTSProvider(settings.languages.voices, settings.languages.rates)
        tts = LaptopTTSProvider(client, edge)
        pipelines = {}
        try:
            for name, effort in profiles.items():
                session = args.output / name
                pipelines[name] = Pipeline(
                    settings,
                    session,
                    WhisperProvider(settings.stt),
                    OpenAITranslationProvider(
                        env.openai_api_key, env.translation_model, client, reasoning_effort=effort
                    ),
                    tts,
                    {
                        d.device_id: VirtualAudioOutput(session / d.device_id, timed=False)
                        for d in settings.devices
                    },
                )
                await pipelines[name].start()
            with (args.output / "trials.jsonl").open("x", encoding="utf-8") as journal:
                for number in range(args.rounds + 1):
                    arms = tuple(profiles) if number % 2 == 0 else tuple(reversed(profiles))
                    pair = []
                    for name in arms:
                        row = await trial(pipelines[name], name, number)
                        rows.append(row)
                        pair.append(row)
                        journal.write(json.dumps(row, ensure_ascii=False) + "\n")
                        journal.flush()
                        print(
                            name,
                            number,
                            row["status"],
                            "first_playback_ms=",
                            row["first_playback_ms"],
                            flush=True,
                        )
                    if any(
                        not any(r["translation_text"] for r in row["languages"].values())
                        for row in pair
                    ):
                        stopped = True
                        break
        finally:
            await asyncio.gather(*(pipeline.close(drain=False) for pipeline in pipelines.values()))
    report = {
        "public_fixture": PUBLIC_TEXT,
        "model": env.translation_model,
        "efforts": profiles,
        "warmup_excluded": True,
        "virtual_output": True,
        "input": "text; STT not timed",
        "stopped_after_translation_failure": stopped,
        "metrics": {
            name: summarize(
                [row for row in rows if row["trial"] and row["arm"] == name],
                settings.languages.targets,
            )
            for name in profiles
        },
        "rows": rows,
    }
    (args.output / "comparison.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if stopped or any(m["completed"] != args.rounds for m in report["metrics"].values()):
        raise SystemExit("Incomplete trials; see comparison.json for per-stage coverage.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rounds", type=int, choices=range(1, 16), default=12)
    parser.add_argument("--effort", choices=("none", "low"), default="none")
    asyncio.run(measure(parser.parse_args()))


if __name__ == "__main__":
    main()
