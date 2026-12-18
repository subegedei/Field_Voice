import asyncio
from collections import Counter
from pathlib import Path

from fieldvoice.audio.audio_converter import write_tone
from fieldvoice.core.exceptions import PermanentProviderError


class MockTTSProvider:
    def __init__(self, duration: float = 0.16, delay: float = 0.02):
        self.duration = duration
        self.delay = delay
        self.delays: dict[str, float] = {}
        self.fail_languages: set[str] = set()
        self.calls: Counter = Counter()

    async def synthesize(self, text: str, language: str, output_path: Path) -> Path:
        self.calls[(text, language)] += 1
        await asyncio.sleep(self.delays.get(language, self.delay))
        if language in self.fail_languages:
            raise PermanentProviderError("Injected TTS failure")
        sequence = int(output_path.stem.split("_")[0])
        frequency = {"vi": 440, "th": 660, "ne": 880}.get(language, 1100)
        return await asyncio.to_thread(
            write_tone, output_path, frequency, self.duration + (sequence % 5) * 0.005, sequence
        )
