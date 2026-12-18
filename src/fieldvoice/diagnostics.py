"""Local readiness checks. Never contacts a service or exposes credential values."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fieldvoice.core.settings import Environment, Settings


def readiness(settings: Settings, *, tts_only: bool = False) -> dict:
    env = Environment()
    real = tts_only or settings.app.mode != "full_mock"
    packages = ["numpy", "soundfile", "sounddevice", "PySide6", "qasync"]
    if real:
        packages += ["edge_tts", "av"]
    if real and not tts_only:
        packages += ["openai", "faster_whisper"]
    missing = [name for name in packages if importlib.util.find_spec(name) is None]
    problems = [f"Missing package: {name}; run uv sync --extra ai" for name in missing]
    if real and not tts_only:
        if not env.openai_api_key:
            problems.append("Set OPENAI_API_KEY in .env")
        if not env.translation_model:
            problems.append("Set TRANSLATION_MODEL in .env to a model available to your account")
        if settings.stt.local_files_only:
            folder = Path(settings.stt.model)
            required = (
                "model.bin",
                "config.json",
                "tokenizer.json",
                "preprocessor_config.json",
                "vocabulary.json",
            )
            if any(not (folder / name).is_file() for name in required):
                problems.append(
                    "Local STT model missing runtime files; run scripts/prepare_dialect_model.ps1"
                )
    if real:
        for language in settings.languages.targets:
            if language not in settings.languages.voices:
                problems.append(f"No TTS voice configured for {language}")
    return {
        "check": "tts_only" if tts_only else settings.app.mode,
        "ready_for_attempt": not problems,
        "openai_key_configured": bool(env.openai_api_key),
        "translation_model_configured": bool(env.translation_model),
        "missing_packages": missing,
        "stt_model": settings.stt.model,
        "stt_local_files_only": settings.stt.local_files_only,
        "problems": problems,
        "not_checked": [
            "remote authentication",
            "network/service availability",
            "voice quality",
            "STT model inference/accuracy",
            "physical audio devices",
        ],
    }
