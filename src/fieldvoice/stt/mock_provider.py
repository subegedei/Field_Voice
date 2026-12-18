import asyncio
import hashlib
import json
from pathlib import Path

from fieldvoice.core.exceptions import PermanentProviderError


class MockSTTProvider:
    def __init__(self):
        self.delay = 0.02
        self.fault: str | None = None

    async def transcribe(self, audio_path: Path) -> str:
        await asyncio.sleep(self.delay)
        if self.fault == "error":
            raise PermanentProviderError("Injected STT failure")
        if self.fault == "empty":
            return ""
        if self.fault == "timeout":
            await asyncio.sleep(3600)
        # Explicit, hash-bound fixture mapping. Never pretend arbitrary WAV was recognized.
        sidecar = audio_path.with_suffix(".mock.json")
        if not sidecar.exists():
            raise PermanentProviderError("Mock WAV requires a matching .mock.json fixture")
        data = json.loads(sidecar.read_text(encoding="utf-8"))
        digest = await asyncio.to_thread(
            lambda: hashlib.sha256(audio_path.read_bytes()).hexdigest()
        )
        if data["sha256"] != digest:
            raise PermanentProviderError("Mock audio fixture checksum mismatch")
        return data["text"]
