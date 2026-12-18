from __future__ import annotations

import asyncio
import shutil
import time
from pathlib import Path

from fieldvoice.audio.audio_converter import wav_duration
from fieldvoice.core.exceptions import DeviceError


class VirtualAudioOutput:
    """Saves a PCM WAV; timed mode simulates duration, never plays a speaker."""

    def __init__(self, folder: Path, timed: bool = True):
        self.folder = folder
        self.timed = timed
        self.connected = True
        self.is_open = False
        self.fault: str | None = None
        self.delay = 0.0
        self._stop = asyncio.Event()

    async def open(self) -> None:
        if not self.connected:
            raise DeviceError("Virtual device disconnected")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.is_open = True

    async def play(self, audio_path: Path) -> None:
        if not self.is_open or not self.connected:
            raise DeviceError("Virtual device disconnected")
        if self.fault == "start":
            raise DeviceError("Injected playback start failure")
        self._stop.clear()
        duration = await asyncio.to_thread(wav_duration, audio_path)
        if self.fault == "hang":
            await self._stop.wait()
            raise DeviceError("Unresponsive device stopped")
        delay = (duration if self.timed else 0) + self.delay
        deadline = time.perf_counter() + delay
        while time.perf_counter() < deadline:
            if not self.connected or self._stop.is_set():
                raise DeviceError("Playback interrupted or device disconnected")
            await asyncio.sleep(min(0.01, max(0, deadline - time.perf_counter())))
            if self.fault == "during":
                raise DeviceError("Injected mid-playback failure")
        if not self.connected or self._stop.is_set():
            raise DeviceError("Playback interrupted")
        await asyncio.to_thread(shutil.copyfile, audio_path, self.folder / audio_path.name)

    async def stop(self) -> None:
        self._stop.set()

    async def close(self) -> None:
        await self.stop()
        self.is_open = False

    async def health_check(self) -> bool:
        return self.connected and self.is_open
