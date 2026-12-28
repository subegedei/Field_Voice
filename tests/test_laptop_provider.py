from unittest.mock import AsyncMock, Mock

import pytest

from fieldvoice.core.exceptions import TransientProviderError
from fieldvoice.tts.laptop_provider import LaptopTTSProvider


async def test_laptop_routes_only_vietnamese_to_openai(tmp_path, monkeypatch):
    client, edge = Mock(), AsyncMock()
    client.audio.speech.create = AsyncMock(return_value=Mock(content=b"audio"))
    decode = Mock()
    monkeypatch.setattr("fieldvoice.tts.laptop_provider._decode", decode)
    provider = LaptopTTSProvider(client, edge)
    target = tmp_path / "vi.wav"
    await provider.synthesize("test", "vi", target)
    decode.assert_called_once_with(b"audio", target)
    for lang in ("ne", "th"):
        await provider.synthesize("test", lang, tmp_path / f"{lang}.wav")
    assert edge.synthesize.await_count == 2
    client.audio.speech.create.assert_awaited_once()


async def test_laptop_failure_never_switches_provider(tmp_path):
    client, edge = Mock(), AsyncMock()
    client.audio.speech.create = AsyncMock(side_effect=TimeoutError)
    with pytest.raises(TransientProviderError):
        await LaptopTTSProvider(client, edge).synthesize("test", "vi", tmp_path / "vi.wav")
    edge.synthesize.assert_not_awaited()
