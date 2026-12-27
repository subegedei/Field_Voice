import asyncio
import sys
import threading
from types import SimpleNamespace

import numpy as np
import pytest

from fieldvoice.audio.audio_converter import write_tone
from fieldvoice.audio.real_output import RealAudioOutput
from fieldvoice.audio.recorder import Recorder
from fieldvoice.audio.virtual_output import VirtualAudioOutput
from fieldvoice.core.exceptions import DeviceError, FieldVoiceError
from fieldvoice.core.settings import AudioConfig


async def test_real_output_uses_independent_stream_instances(monkeypatch, tmp_path):
    streams = []

    class Stream:
        def __init__(self, **kwargs):
            self.active = False
            self.writes = []
            streams.append(self)

        def start(self):
            self.active = True

        def stop(self):
            self.active = False

        def close(self):
            self.active = False

        def abort(self):
            self.active = False

        def write(self, samples):
            self.writes.append(samples.shape)
            return False

    monkeypatch.setitem(sys.modules, "sounddevice", SimpleNamespace(OutputStream=Stream))
    monkeypatch.setattr(
        "fieldvoice.audio.real_output.resolve_device",
        lambda *args: SimpleNamespace(index=1, sample_rate=48000, output_channels=2),
    )
    first, second = RealAudioOutput("A", "WASAPI"), RealAudioOutput("B", "WASAPI")
    path = write_tone(tmp_path / "tone.wav", 440, 0.03)
    try:
        await first.open()
        await second.open()
        await asyncio.gather(first.play(path), second.play(path))
        assert first.stream is not second.stream
        assert len(streams) == 2 and all(stream.writes for stream in streams)
        assert all(shape[1] == 2 for stream in streams for shape in stream.writes)
    finally:
        await first.close()
        await second.close()


@pytest.mark.parametrize("fault", ["start", "during", "hang"])
async def test_virtual_faults_are_observable(tmp_path, fault):
    output = VirtualAudioOutput(tmp_path / "speaker", timed=True)
    path = write_tone(tmp_path / "tone.wav", 440, 0.05)
    await output.open()
    output.fault = fault
    with pytest.raises((DeviceError, TimeoutError)):
        await asyncio.wait_for(output.play(path), 0.1)
    assert not (output.folder / "tone.wav").exists()
    await output.close()


async def test_virtual_missing_file_and_reconnect(tmp_path):
    output = VirtualAudioOutput(tmp_path / "speaker")
    output.connected = False
    with pytest.raises(DeviceError):
        await output.open()
    output.connected = True
    await output.open()
    assert await output.health_check()
    with pytest.raises(FieldVoiceError):
        await output.play(tmp_path / "missing.wav")
    await output.close()
    assert not await output.health_check()


async def test_cancelled_native_play_is_joined_before_alarm(monkeypatch, tmp_path):
    output = RealAudioOutput("fake", "WASAPI")
    entered, released = threading.Event(), threading.Event()
    calls, active = [], []

    def play(path):
        active.append(path.name)
        assert len(active) == 1
        try:
            calls.append(path.name)
            if path.name == "normal.wav":
                entered.set()
                assert released.wait(2)
        finally:
            active.remove(path.name)

    async def stop():
        released.set()

    monkeypatch.setattr(output, "_play", play)
    monkeypatch.setattr(output, "stop", stop)
    normal = asyncio.create_task(output.play(tmp_path / "normal.wav"))
    assert await asyncio.to_thread(entered.wait, 1)
    normal.cancel()
    with pytest.raises(asyncio.CancelledError):
        await normal
    await output.play(tmp_path / "alarm.wav")
    assert calls == ["normal.wav", "alarm.wav"] and not active


async def test_stopped_stream_restarts_for_next_playback(monkeypatch, tmp_path):
    writes = []
    stream = SimpleNamespace(active=False)

    def start():
        stream.active = True

    stream.start = start
    stream.stop = lambda: setattr(stream, "active", False)
    stream.write = lambda data: writes.append(data.shape) or False
    output = RealAudioOutput("fake", "WASAPI")
    output.stream = stream
    output.device = SimpleNamespace(sample_rate=16000)
    path = write_tone(tmp_path / "tone.wav", 440, 0.02)
    await output.play(path)
    assert stream.active and writes


async def test_recorder_resamples_bounds_and_detects_silence(monkeypatch, tmp_path):
    callback_holder = []

    class Stream:
        def __init__(self, **kwargs):
            callback_holder.append(kwargs["callback"])

        def start(self):
            pass

        def stop(self):
            pass

        def close(self):
            pass

    def unsupported(**kwargs):
        raise RuntimeError("16k unsupported")

    fake = SimpleNamespace(
        InputStream=Stream,
        query_devices=lambda *args: {"default_samplerate": 48000},
        check_input_settings=unsupported,
        PortAudioError=RuntimeError,
    )
    monkeypatch.setitem(sys.modules, "sounddevice", fake)
    recorder = Recorder(AudioConfig(min_recording_seconds=0.1, max_recording_seconds=0.2))
    await recorder.start()
    callback_holder[-1](np.ones((12000, 1), dtype=np.float32) * 0.1, 12000, None, None)
    assert recorder.full and recorder.count == 9600
    path = await recorder.stop(tmp_path / "recorded.wav")
    import soundfile as sf

    assert sf.info(path).samplerate == 16000
    await recorder.start()
    callback_holder[-1](np.zeros((9600, 1), dtype=np.float32), 9600, None, None)
    with pytest.raises(FieldVoiceError, match="Silence"):
        await recorder.stop(tmp_path / "silent.wav")


async def test_recorder_cancel_creates_no_file(monkeypatch, tmp_path):
    recorder = Recorder(AudioConfig())
    recorder.frames.append(np.ones((100, 1)))
    assert await recorder.stop() is None
    assert not recorder.frames


async def test_cancel_during_native_recorder_open_closes_late_stream(monkeypatch):
    recorder = Recorder(AudioConfig())
    entered, release = threading.Event(), threading.Event()
    closed = []

    class Stream:
        def stop(self):
            pass

        def close(self):
            closed.append(True)

    def opening(device):
        entered.set()
        assert release.wait(2)
        recorder.stream = Stream()

    monkeypatch.setattr(recorder, "_start", opening)
    task = asyncio.create_task(recorder.start())
    assert await asyncio.to_thread(entered.wait, 1)
    task.cancel()
    await asyncio.sleep(0)
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert recorder.stream is None and closed == [True]
