from __future__ import annotations

import asyncio
import threading
from collections import deque
from pathlib import Path

import numpy as np
import soundfile as sf

from fieldvoice.audio.audio_converter import convert
from fieldvoice.core.exceptions import FieldVoiceError
from fieldvoice.core.settings import AudioConfig


class Recorder:
    def __init__(self, config: AudioConfig):
        self.config = config
        self.stream = None
        self.frames: deque[np.ndarray] = deque()
        self.count = 0
        self.rate = 16000
        self.level = 0.0
        self.full = False
        self.lock = threading.Lock()
        self.error: str | None = None

    def _start(self, device: int | None) -> None:
        import sounddevice as sd

        if self.stream is not None:
            raise FieldVoiceError("Recording already active")
        self.frames.clear()
        self.count, self.full, self.error = 0, False, None
        info = sd.query_devices(device, "input")
        try:
            sd.check_input_settings(device=device, channels=1, samplerate=16000)
            self.rate = 16000
        except sd.PortAudioError:
            self.rate = int(info["default_samplerate"])

        def callback(indata, frames, timing, status) -> None:
            with self.lock:
                if status:
                    self.error = "Input overflow or stream error"
                available = round(self.rate * self.config.max_recording_seconds) - self.count
                take = min(frames, max(0, available))
                if take:
                    self.frames.append(indata[:take].copy())
                    self.count += take
                    self.level = float(np.sqrt(np.mean(indata[:take] ** 2)))
                self.full = take < frames or self.count >= round(
                    self.rate * self.config.max_recording_seconds
                )

        self.stream = sd.InputStream(
            device=device, samplerate=self.rate, channels=1, dtype="float32", callback=callback
        )
        try:
            self.stream.start()
        except Exception:
            try:
                self.stream.close()
            finally:
                self.stream = None
            raise FieldVoiceError("Microphone stream failed to start") from None

    async def start(self, device: int | None = None) -> None:
        # Cancelling to_thread does not stop native opening. Join it before cleanup,
        # so closing the window cannot leave a microphone that opens afterwards.
        opening = asyncio.create_task(asyncio.to_thread(self._start, device))
        try:
            await asyncio.shield(opening)
        except asyncio.CancelledError:
            try:
                await opening
            finally:
                await self.stop()
            raise

    def _stop(self, path: Path | None) -> Path | None:
        if self.stream:
            stream, self.stream = self.stream, None
            try:
                stream.stop()
            finally:
                stream.close()
        if path is None:
            self.frames.clear()
            return None
        if self.error:
            raise FieldVoiceError(self.error)
        if self.count / self.rate < self.config.min_recording_seconds:
            raise FieldVoiceError("Recording too short")
        data = np.concatenate(list(self.frames))
        self.frames.clear()
        if float(np.sqrt(np.mean(data**2))) < self.config.silence_rms:
            raise FieldVoiceError("Silence detected; no instruction submitted")
        path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(path), convert(data, self.rate, 16000), 16000, subtype="PCM_16")
        return path

    async def stop(self, path: Path | None = None) -> Path | None:
        return await asyncio.to_thread(self._stop, path)
