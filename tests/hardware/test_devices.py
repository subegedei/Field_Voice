"""Physical tests are never auto-passed when devices are missing."""

import asyncio
import os
from pathlib import Path

import pytest

from fieldvoice.audio.audio_converter import write_tone
from fieldvoice.audio.device_manager import list_devices
from fieldvoice.audio.real_output import RealAudioOutput
from fieldvoice.core.settings import load_settings

pytestmark = pytest.mark.hardware


@pytest.fixture
def hardware_settings():
    path = os.getenv("FIELDVOICE_HARDWARE_CONFIG")
    if not path:
        pytest.skip("Not Verified: set FIELDVOICE_HARDWARE_CONFIG to an approved real-device YAML")
    return load_settings(Path(path), "hardware_demo")


def test_real_device_discovery(hardware_settings):
    assert any(d.output_channels > 0 for d in list_devices())


@pytest.mark.parametrize("count", [1, 2, 3])
async def test_independent_real_streams(hardware_settings, tmp_path, count):
    if len(hardware_settings.devices) < count:
        pytest.skip(f"Not Verified: requires {count} independent physical outputs")
    outputs = [
        RealAudioOutput(d.device_name, d.host_api) for d in hardware_settings.devices[:count]
    ]
    files = [write_tone(tmp_path / f"tone_{i}.wav", 440 + i * 220, 1) for i in range(count)]
    try:
        for output in outputs:
            await output.open()
        await asyncio.gather(*(o.play(f) for o, f in zip(outputs, files, strict=True)))
        assert all([await output.health_check() for output in outputs])
    finally:
        await asyncio.gather(*(output.close() for output in outputs))
