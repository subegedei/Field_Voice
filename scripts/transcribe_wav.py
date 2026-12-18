"""Local STT only: no translation API and no speaker playback."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

from fieldvoice.audio.audio_converter import read_wav
from fieldvoice.core.settings import load_settings
from fieldvoice.stt.whisper_provider import WhisperProvider
from fieldvoice.translation.terminology import Terminology


async def transcribe(path: Path, config: Path) -> dict:
    settings = load_settings(config)
    await asyncio.to_thread(read_wav, path, settings.audio.max_recording_seconds)
    started = time.perf_counter()
    hint = Terminology().stt_hint() if settings.stt.use_terminology_hints else None
    text = await WhisperProvider(settings.stt, hotwords=hint).transcribe(path)
    return {
        "model": settings.stt.model,
        "text": text,
        "latency_ms": (time.perf_counter() - started) * 1000,
        "translation_performed": False,
        "training_performed": False,
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("wav", type=Path)
    parser.add_argument("--config", type=Path, default=Path("config/dialect.yaml"))
    args = parser.parse_args()
    print(json.dumps(asyncio.run(transcribe(args.wav, args.config)), ensure_ascii=False, indent=2))
