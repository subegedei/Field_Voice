"""Synthetic Korean speech smoke test; not a real-speaker/dialect accuracy evaluation."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from fieldvoice.core.settings import STTConfig
from fieldvoice.stt.model_setup import MODEL_FOLDER
from fieldvoice.stt.whisper_provider import WhisperProvider
from fieldvoice.translation.terminology import Terminology
from fieldvoice.tts.edge_provider import EdgeTTSProvider


async def verify(model: Path, root: Path) -> dict:
    session = root / f"synthetic_smoke_{uuid4().hex[:8]}"
    session.mkdir(parents=True, exist_ok=False)
    tts = EdgeTTSProvider({"ko": "ko-KR-SunHiNeural"}, {})
    hint = Terminology().stt_hint()
    model_path = await asyncio.to_thread(model.resolve)
    stt = WhisperProvider(
        STTConfig(model=str(model_path), device="cpu", local_files_only=True), hotwords=hint
    )
    references = ["안전모를 착용해 주세요.", "자재 세 개를 확인하고 지게차 주변에 접근하지 마세요."]
    results = []
    for number, reference in enumerate(references, 1):
        audio = session / f"{number:06d}_synthetic_ko.wav"
        await asyncio.wait_for(tts.synthesize(reference, "ko", audio), 30)
        started = time.perf_counter()
        recognized = await asyncio.wait_for(stt.transcribe(audio), 60)
        results.append(
            {
                "reference": reference,
                "recognized_text": recognized,
                "latency_ms": (time.perf_counter() - started) * 1000,
                "audio_file": audio.name,
                "nonempty_transcription": bool(recognized.strip()),
            }
        )
    provenance = await asyncio.to_thread(
        lambda: json.loads((model / "provenance.json").read_text(encoding="utf-8"))
    )
    report = {
        "checked_at": datetime.now(UTC).isoformat(),
        "model_path": str(model_path),
        "provenance": provenance,
        "input_origin": "synthetic_korean_tts_not_human_recording",
        "real_dialect_accuracy": "not_verified",
        "training_performed": False,
        "terminology_hint": hint,
        "results": results,
        "session_path": str(session.resolve()),
    }
    (session / "verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, default=Path("models") / MODEL_FOLDER)
    parser.add_argument("--output", type=Path, default=Path("outputs/dialect-validation"))
    args = parser.parse_args()
    result = asyncio.run(verify(args.model, args.output))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if all(row["nonempty_transcription"] for row in result["results"]) else 1)
