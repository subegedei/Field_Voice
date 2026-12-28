from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from fieldvoice.audio.real_output import RealAudioOutput
from fieldvoice.audio.virtual_output import VirtualAudioOutput
from fieldvoice.core.exceptions import FieldVoiceError
from fieldvoice.core.settings import Environment, Settings
from fieldvoice.pipeline.orchestrator import Pipeline
from fieldvoice.stt.mock_provider import MockSTTProvider
from fieldvoice.translation.mock_provider import MockTranslationProvider
from fieldvoice.translation.terminology import Terminology
from fieldvoice.tts.mock_provider import MockTTSProvider


def build_pipeline(settings: Settings, session: Path | None = None) -> Pipeline:
    session = session or settings.app.output_root / (
        datetime.now(UTC).strftime("session_%Y%m%d_%H%M%S_") + uuid4().hex[:8]
    )
    if settings.app.mode == "full_mock":
        stt = MockSTTProvider()
        translator = MockTranslationProvider(settings.simulation.delay_seconds)
        tts = MockTTSProvider(settings.simulation.tone_seconds, settings.simulation.delay_seconds)
    else:
        from fieldvoice.stt.whisper_provider import WhisperProvider
        from fieldvoice.translation.openai_provider import OpenAITranslationProvider
        from fieldvoice.tts.edge_provider import EdgeTTSProvider

        env = Environment()
        try:
            stt = WhisperProvider(
                settings.stt,
                hotwords=Terminology().stt_hint() if settings.stt.use_terminology_hints else None,
            )
            translator = OpenAITranslationProvider(
                env.openai_api_key,
                env.translation_model,
                reasoning_effort=env.translation_reasoning_effort,
            )
            tts = EdgeTTSProvider(settings.languages.voices, settings.languages.rates)
            if env.fieldvoice_openai_vi_tts:
                from fieldvoice.tts.laptop_provider import LaptopTTSProvider

                tts = LaptopTTSProvider(translator.client, tts)
        except ImportError as exc:
            raise FieldVoiceError("Install real providers with: uv sync --extra ai") from exc
    outputs = {
        d.device_id: VirtualAudioOutput(
            session / d.device_id, settings.simulation.playback_mode == "timed"
        )
        if d.output_type == "virtual"
        else RealAudioOutput(d.device_name, d.host_api)
        for d in settings.devices
    }
    return Pipeline(settings, session, stt, translator, tts, outputs)
