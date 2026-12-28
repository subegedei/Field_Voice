import asyncio
from pathlib import Path

from fieldvoice.core.exceptions import PermanentProviderError, TransientProviderError
from fieldvoice.tts.edge_provider import decode_mp3


def _decode(data: bytes, output: Path) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(".mp3")
    try:
        temp.write_bytes(data)
        return decode_mp3(temp, output)
    finally:
        temp.unlink(missing_ok=True)


class LaptopTTSProvider:
    """Use the existing asynchronous translation client for Vietnamese speech."""

    def __init__(self, client, edge):
        self.client = client
        self.edge = edge

    async def synthesize(self, text: str, language: str, output_path: Path) -> Path:
        if language != "vi":
            return await self.edge.synthesize(text, language, output_path)
        try:
            audio = await self.client.audio.speech.create(
                model="gpt-4o-mini-tts",
                voice="coral",
                input=text,
                instructions="Speak clearly in Vietnamese at a moderate pace.",
                response_format="mp3",
            )
            return await asyncio.to_thread(_decode, audio.content, output_path)
        except PermanentProviderError:
            raise
        except Exception as exc:
            if getattr(exc, "status_code", None) in (400, 401, 403, 404):
                raise PermanentProviderError("OpenAI rejected Vietnamese TTS") from None
            raise TransientProviderError("Vietnamese TTS or decoding failed") from None
