import asyncio
import hashlib
import json

import numpy as np
import pytest
import soundfile as sf
from pydantic import ValidationError

from fieldvoice.audio.audio_converter import convert, normalize_wav, read_wav, write_tone
from fieldvoice.core.exceptions import FieldVoiceError, PermanentProviderError, QueueFullError
from fieldvoice.core.models import Instruction, Status
from fieldvoice.core.settings import Settings, load_settings
from fieldvoice.pipeline.reorder_buffer import ReorderBuffer
from fieldvoice.stt.mock_provider import MockSTTProvider
from fieldvoice.translation.terminology import Terminology
from fieldvoice.tts.mock_provider import MockTTSProvider


async def test_reorder_waits_for_expected_sequence():
    buffer = ReorderBuffer()
    for seq in (1, 3, 6):
        buffer.register(seq)
    buffer.complete(3, None)
    waiting = asyncio.create_task(buffer.next())
    await asyncio.sleep(0)
    assert not waiting.done()
    buffer.complete(1, None)
    assert (await waiting)[0] == 1
    assert (await buffer.next())[0] == 3
    buffer.complete(6, None)
    assert (await buffer.next())[0] == 6


async def test_reorder_rejects_unknown_and_duplicate():
    buffer = ReorderBuffer()
    buffer.register(1)
    with pytest.raises(ValueError):
        buffer.register(1)
    with pytest.raises(ValueError):
        buffer.complete(2, None)


async def test_reorder_priority_exception():
    buffer = ReorderBuffer(priority_enabled=True)
    buffer.register(1)
    buffer.register(2, 0)
    buffer.complete(2, None)
    assert (await buffer.next())[0] == 2


@pytest.mark.parametrize(
    "patch",
    [
        {"queue": {"max_input_size": 0}},
        {"languages": {"targets": ["vi", "vi"]}},
        {"languages": {"targets": ["../vi"]}},
        {"audio": {"min_recording_seconds": 31, "max_recording_seconds": 30}},
        {"retry": {"max_attempts": 0}},
        {"unknown_setting": 1},
    ],
)
def test_invalid_settings(settings, patch):
    from fieldvoice.core.settings import merge

    with pytest.raises(ValidationError):
        Settings.model_validate(merge(settings.model_dump(), patch))


def test_duplicate_device_mapping(settings):
    data = settings.model_dump()
    data["app"]["mode"] = "hardware_demo"
    for device in data["devices"]:
        device.update(output_type="real", device_name="Same", host_api="WASAPI")
    with pytest.raises(ValidationError):
        Settings.model_validate(data)


def test_terminology_preserves_quantity_negation_and_raw():
    original = "지개차 3대는 왼쪽으로 옮기지 마세요."
    corrected, changes = Terminology().correct(original)
    assert corrected == "지게차 3대는 왼쪽으로 옮기지 마세요."
    assert original == "지개차 3대는 왼쪽으로 옮기지 마세요."
    assert changes == [{"from": "지개차", "to": "지게차", "reason": "explicit_dictionary_alias"}]
    assert "지게차" in Terminology().for_text(corrected)


@pytest.mark.parametrize("content", [b"", b"not-a-wave", b"RIFF\x00\x00\x00\x00WAVE"])
def test_invalid_wav(tmp_path, content):
    path = tmp_path / "bad.wav"
    path.write_bytes(content)
    with pytest.raises(FieldVoiceError):
        read_wav(path)


def test_wav_normalization_and_limits(tmp_path):
    source = tmp_path / "stereo.wav"
    sf.write(source, np.ones((48000, 2)) * 0.1, 48000)
    target = normalize_wav(source, tmp_path / "mono.wav")
    info = sf.info(target)
    assert info.channels == 1 and info.samplerate == 16000 and info.subtype == "PCM_16"
    with pytest.raises(FieldVoiceError):
        read_wav(source, max_seconds=0.5)
    assert convert(np.ones((1600, 1)), 16000, 48000, 2).shape == (4800, 2)


@pytest.mark.parametrize("language,frequency", [("vi", 440), ("th", 660), ("ne", 880)])
async def test_mock_tts_wav_and_frequency(tmp_path, language, frequency):
    path = await MockTTSProvider(0.2, 0).synthesize(
        "test", language, tmp_path / f"000001_{language}.wav"
    )
    samples, rate = sf.read(path)
    spectrum = np.abs(np.fft.rfft(samples))
    peak = np.fft.rfftfreq(len(samples), 1 / rate)[np.argmax(spectrum)]
    assert abs(peak - frequency) < 8
    assert sf.info(path).subtype == "PCM_16"


async def test_mock_stt_requires_explicit_matching_fixture(tmp_path):
    path = write_tone(tmp_path / "fixture.wav", 440, 0.4)
    provider = MockSTTProvider()
    with pytest.raises(PermanentProviderError):
        await provider.transcribe(path)
    path.with_suffix(".mock.json").write_text(
        json.dumps(
            {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "text": "지개차 주변에 접근하지 마세요.",
            }
        ),
        encoding="utf-8",
    )
    assert (await provider.transcribe(path)).startswith("지개차")
    path.write_bytes(b"changed")
    with pytest.raises(PermanentProviderError):
        await provider.transcribe(path)


def test_terminal_state_cannot_be_reopened():
    item = Instruction(1, "A", "text", ["vi"])
    item.transition(Status.QUEUED)
    item.transition(Status.COMPLETED)
    with pytest.raises(ValueError):
        item.transition(Status.PLAYING)


async def test_sequence_capacity_and_queue_accounting(settings, pipeline_factory):
    settings.queue.max_input_size = 1
    async with pipeline_factory() as pipeline:
        first = await pipeline.submit(text="one")
        with pytest.raises(QueueFullError):
            await pipeline.submit(text="two")
        assert first.sequence_id == 1 and pipeline.sequence == 1
        await pipeline.wait_idle(5)
        assert pipeline.input.empty()


def test_yaml_overlay(tmp_path):
    path = tmp_path / "override.yaml"
    path.write_text("queue: {max_input_size: 7}", encoding="utf-8")
    assert load_settings(path, "full_mock").queue.max_input_size == 7


def test_explicit_profile_mode_wins_over_default_env_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_MODE", "full_mock")
    path = tmp_path / "software.yaml"
    path.write_text("app: {mode: software_demo}", encoding="utf-8")
    assert load_settings(path).app.mode == "software_demo"
    assert load_settings(path, "full_mock").app.mode == "full_mock"
