"""Create original/filtered WAV pairs locally, with no AI or playback requests."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from uuid import uuid4

import numpy as np
import soundfile as sf

from fieldvoice.audio.audio_converter import normalize_wav
from fieldvoice.audio.noise_reduction import preprocess_wav
from fieldvoice.core.settings import AudioConfig


def compare_audio(source: Path, output_root: Path, audio: AudioConfig) -> dict:
    folder = output_root / f"audio_compare_{uuid4().hex}"
    folder.mkdir(parents=True, exist_ok=False)
    original, processed = folder / "before.wav", folder / "after.wav"
    normalize_wav(source, original, audio.max_recording_seconds)
    config = audio.noise_reduction.model_copy(update={"enabled": True})
    preprocess_wav(original, processed, config, audio.max_recording_seconds)
    results = []
    for name, path in (("before", original), ("after", processed)):
        samples, rate = sf.read(path, dtype="float32")
        results.append(
            {
                "variant": name,
                "file": str(path.resolve()),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "sample_rate": rate,
                "frames": len(samples),
                "rms": float(np.sqrt(np.mean(samples**2))),
                "peak": float(np.max(np.abs(samples))),
            }
        )
    report = {
        "operation": "local_audio_comparison",
        "remote_requests": 0,
        "playback": False,
        "algorithm": "spectral_subtraction",
        "parameters": config.model_dump(),
        "results": results,
        "not_checked": ["speech intelligibility", "STT accuracy", "real field noise quality"],
    }
    (folder / "comparison.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report
