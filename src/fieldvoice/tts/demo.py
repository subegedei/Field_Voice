"""Real TTS from explicitly prepared text; no automatic translation or STT."""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from pydantic import Field, model_validator

from fieldvoice.audio.audio_converter import read_wav
from fieldvoice.core.exceptions import FieldVoiceError
from fieldvoice.core.settings import ROOT, Settings, StrictModel
from fieldvoice.tts.edge_provider import EdgeTTSProvider


class PreparedTranslations(StrictModel):
    source_text: str = Field(min_length=1, max_length=4000)
    translations: dict[str, str] = Field(min_length=1)

    @model_validator(mode="after")
    def nonempty_text(self) -> PreparedTranslations:
        if not self.source_text.strip() or any(
            not value.strip() or len(value) > 4000 for value in self.translations.values()
        ):
            raise ValueError("Source and translations must contain 1–4000 nonblank characters")
        return self


def prepared_text(source_text: str | None, path: Path | None) -> tuple[PreparedTranslations, str]:
    if path is not None:
        data = PreparedTranslations.model_validate_json(path.read_text(encoding="utf-8"))
        if source_text is not None and source_text.strip() != data.source_text.strip():
            raise FieldVoiceError("--text must match source_text in the supplied translations file")
        return data, "user_supplied_not_independently_verified"
    source = source_text or "안전모를 착용해 주세요."
    examples = json.loads((ROOT / "fixtures/mock_translations.json").read_text(encoding="utf-8"))
    if source not in examples:
        raise FieldVoiceError(
            "No prepared translation for this sentence. Use --translations with a UTF-8 JSON file. "
            "This command does not translate arbitrary Korean text."
        )
    return PreparedTranslations(
        source_text=source, translations=examples[source]
    ), "fixture_unreviewed"


async def run_tts_demo(
    settings: Settings, source_text: str | None = None, translations_path: Path | None = None
) -> dict:
    data, origin = prepared_text(source_text, translations_path)
    languages = list(data.translations)
    if not set(languages) <= set(settings.languages.targets):
        raise FieldVoiceError("Prepared translations contain an unconfigured target language")
    if any(language not in settings.languages.voices for language in languages):
        raise FieldVoiceError("No TTS voice configured for a prepared translation language")
    session = settings.app.output_root / (
        datetime.now(UTC).strftime("real_tts_%Y%m%d_%H%M%S_") + uuid4().hex[:8]
    )
    session.mkdir(parents=True, exist_ok=False)
    provider = EdgeTTSProvider(
        {lang: settings.languages.voices[lang] for lang in languages}, settings.languages.rates
    )
    semaphore = asyncio.Semaphore(settings.queue.max_concurrent_tts)

    async def language_result(language: str) -> dict:
        destination = session / f"000001_{language}.wav"
        started = time.perf_counter()
        try:
            async with semaphore:
                await asyncio.wait_for(
                    provider.synthesize(data.translations[language], language, destination),
                    settings.timeout.tts_seconds,
                )
            audio, rate = await asyncio.to_thread(read_wav, destination, 600)
            if not len(audio) or rate != 16000 or audio.shape[1] != 1:
                raise FieldVoiceError("Unexpected synthesized audio format")
            digest = await asyncio.to_thread(
                lambda: hashlib.sha256(destination.read_bytes()).hexdigest()
            )
            return {
                "language": language,
                "status": "COMPLETED",
                "file": destination.name,
                "voice": settings.languages.voices[language],
                "sample_rate": rate,
                "channels": audio.shape[1],
                "duration_seconds": len(audio) / rate,
                "latency_ms": (time.perf_counter() - started) * 1000,
                "sha256": digest,
            }
        except Exception as exc:
            destination.unlink(missing_ok=True)
            return {
                "language": language,
                "status": "FAILED",
                "error_code": type(exc).__name__,
                "error_message": str(exc)
                if isinstance(exc, FieldVoiceError)
                else type(exc).__name__,
            }

    results = await asyncio.gather(*(language_result(lang) for lang in languages))
    manifest = {
        "kind": "real_tts_from_prepared_translations",
        "provider": "edge_tts",
        "mock_audio": False,
        "automatic_translation_performed": False,
        "translation_origin": origin,
        "source_text": data.source_text,
        "prepared_translations": data.translations,
        "session_path": str(session.resolve()),
        "created_at": datetime.now(UTC).isoformat(),
        "results": results,
        "quality_review": "not_verified",
        "physical_playback": "not_performed",
    }
    # This explicit export command retains its text/audio; it never plays a physical device.
    (session / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest
