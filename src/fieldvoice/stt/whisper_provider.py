from __future__ import annotations

import asyncio
import logging
import threading
from pathlib import Path

from fieldvoice.core.exceptions import PermanentProviderError
from fieldvoice.core.settings import STTConfig


class WhisperProvider:
    def __init__(self, config: STTConfig, hotwords: str | None = None):
        self.config = config
        self.hotwords = hotwords
        self.model = None
        # A timed-out to_thread call continues in native code. Lock covers that case too.
        self.lock = threading.Lock()

    def _transcribe(self, path: Path) -> str:
        from faster_whisper import WhisperModel

        with self.lock:
            if self.config.local_files_only:
                folder = Path(self.config.model)
                required = (
                    "model.bin",
                    "config.json",
                    "tokenizer.json",
                    "preprocessor_config.json",
                    "vocabulary.json",
                )
                if any(not (folder / name).is_file() for name in required):
                    raise PermanentProviderError(
                        "Local STT model is missing runtime files. "
                        "Run scripts/prepare_dialect_model.ps1"
                    )
            try:
                if self.model is None:
                    self.model = WhisperModel(
                        self.config.model,
                        device=self.config.device,
                        compute_type="int8" if self.config.device == "cpu" else "default",
                        local_files_only=self.config.local_files_only,
                    )
                segments, _ = self.model.transcribe(
                    str(path), language="ko", vad_filter=self.config.vad, hotwords=self.hotwords
                )
                return " ".join(segment.text.strip() for segment in segments).strip()
            except Exception:
                if self.config.device != "cpu" and self.config.allow_cpu_fallback:
                    logging.getLogger(__name__).warning(
                        "STT GPU failed; explicit CPU fallback enabled"
                    )
                    self.config.device = "cpu"
                    self.model = WhisperModel(
                        self.config.model,
                        device="cpu",
                        compute_type="int8",
                        local_files_only=self.config.local_files_only,
                    )
                    segments, _ = self.model.transcribe(
                        str(path), language="ko", vad_filter=self.config.vad, hotwords=self.hotwords
                    )
                    return " ".join(segment.text.strip() for segment in segments).strip()
                raise PermanentProviderError("STT initialization or inference failed") from None

    async def transcribe(self, audio_path: Path) -> str:
        return await asyncio.to_thread(self._transcribe, audio_path)
