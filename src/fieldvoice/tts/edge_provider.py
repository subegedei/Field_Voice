from __future__ import annotations

import asyncio
from pathlib import Path

from fieldvoice.core.exceptions import PermanentProviderError, TransientProviderError


def decode_mp3(source: Path, destination: Path) -> Path:
    import av
    import numpy as np
    import soundfile as sf

    chunks = []
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    with av.open(str(source)) as container:
        for frame in container.decode(audio=0):
            chunks.extend(f.to_ndarray().reshape(-1) for f in resampler.resample(frame))
        chunks.extend(f.to_ndarray().reshape(-1) for f in resampler.resample(None))
    if not chunks:
        raise PermanentProviderError("TTS returned no audio")
    sf.write(str(destination), np.concatenate(chunks), 16000, subtype="PCM_16")
    return destination


class EdgeTTSProvider:
    """Unofficial online demo adapter. No service availability guarantee."""

    def __init__(self, voices: dict[str, str], rates: dict[str, str]):
        self.voices, self.rates = voices, rates
        self._validated = False
        self._lock = asyncio.Lock()

    async def _validate_voices(self) -> None:
        async with self._lock:
            if self._validated:
                return
            import edge_tts

            available = {voice["ShortName"] for voice in await edge_tts.list_voices()}
            if any(voice not in available for voice in self.voices.values()):
                raise PermanentProviderError("Configured Edge voice is not currently available")
            self._validated = True

    async def synthesize(self, text: str, language: str, output_path: Path) -> Path:
        if language not in self.voices:
            raise PermanentProviderError("No configured voice for language")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        mp3 = output_path.with_suffix(".mp3")
        try:
            import edge_tts

            await self._validate_voices()
            await edge_tts.Communicate(
                text, self.voices[language], rate=self.rates.get(language, "+0%")
            ).save(str(mp3))
            return await asyncio.to_thread(decode_mp3, mp3, output_path)
        except PermanentProviderError:
            raise
        except Exception as exc:
            status = getattr(exc, "status", None)
            if status in (401, 403, 400, 404):
                raise PermanentProviderError("TTS service rejected request") from None
            raise TransientProviderError("TTS network or decoding failure") from None
        finally:
            mp3.unlink(missing_ok=True)
