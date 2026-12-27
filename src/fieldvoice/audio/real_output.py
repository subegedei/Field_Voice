from __future__ import annotations

import asyncio
import threading
from pathlib import Path

from fieldvoice.audio.audio_converter import convert, read_wav
from fieldvoice.audio.device_manager import resolve_device
from fieldvoice.core.exceptions import DeviceError


class RealAudioOutput:
    def __init__(self, name: str, host_api: str):
        self.name, self.host_api = name, host_api
        self.stream = None
        self.device = None
        self.stop_flag = threading.Event()
        self.lock = threading.Lock()
        self.pending_play: asyncio.Task | None = None
        self.channels = 1

    def _open(self) -> None:
        import sounddevice as sd

        with self.lock:
            self.device = resolve_device(self.name, self.host_api)
            self.channels = min(2, getattr(self.device, "output_channels", 1))
            if self.stream is not None:
                self.stream.close()
            self.stream = sd.OutputStream(
                device=self.device.index,
                samplerate=self.device.sample_rate,
                channels=self.channels,
                dtype="float32",
            )
            self.stream.start()

    async def open(self) -> None:
        await asyncio.to_thread(self._open)

    def _play(self, path: Path) -> None:
        with self.lock:
            if self.stop_flag.is_set():
                raise DeviceError("Playback stopped before native start")
            if self.stream is None:
                raise DeviceError("Audio stream not open")
            if not self.stream.active:
                self.stream.start()
            data, rate = read_wav(path, max_seconds=600)
            samples = convert(data, rate, int(self.device.sample_rate), self.channels)
            for offset in range(0, len(samples), 512):
                if self.stop_flag.is_set():
                    raise DeviceError("Playback stopped")
                if self.stream.write(samples[offset : offset + 512]):
                    raise DeviceError("Audio output underflow")
            # write() queues the final hardware buffer. stop() waits for it to drain.
            self.stream.stop()
            self.stream.start()

    async def play(self, audio_path: Path) -> None:
        if self.pending_play is not None and not self.pending_play.done():
            raise DeviceError("Previous native playback has not stopped")
        self.stop_flag.clear()
        task = asyncio.create_task(asyncio.to_thread(self._play, audio_path))
        self.pending_play = task
        # Retrieve a late driver exception even if cancellation cleanup times out.
        task.add_done_callback(lambda t: None if t.cancelled() else t.exception())
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            try:
                await asyncio.wait_for(self.stop(), 3)
                await asyncio.wait_for(asyncio.shield(task), 3)
            except (Exception, asyncio.CancelledError):
                pass
            raise

    async def stop(self) -> None:
        self.stop_flag.set()
        if self.stream:
            await asyncio.to_thread(self.stream.abort)

    def _close(self) -> None:
        with self.lock:
            if self.stream:
                self.stream.close()
                self.stream = None

    async def close(self) -> None:
        await self.stop()
        await asyncio.to_thread(self._close)

    async def health_check(self) -> bool:
        return self.stream is not None and self.stream.active
