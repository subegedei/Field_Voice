import asyncio
import time

import pytest

from fieldvoice.audio.virtual_output import VirtualAudioOutput
from fieldvoice.core.exceptions import FieldVoiceError, QueueFullError
from fieldvoice.core.models import TERMINAL, Status
from fieldvoice.core.settings import DeviceConfig, Settings


async def wait_until(predicate):
    async with asyncio.timeout(3):
        while not predicate():  # noqa: ASYNC110 - observing asynchronous worker state
            await asyncio.sleep(0.005)


async def test_selected_same_language_receivers_share_one_tts(settings, pipeline_factory):
    settings.devices = [DeviceConfig(device_id=f"worker_{i}", language="vi") for i in range(3)]
    async with pipeline_factory() as p:
        selected = ["worker_0", "worker_2"]
        first = await p.submit(text="first", device_ids=selected)
        selected[:] = ["worker_1"]
        second = await p.submit(text="second", device_ids=selected)
        await p.wait_idle(5)
        assert set(first.playbacks) == {"worker_0", "worker_2"}
        assert set(second.playbacks) == {"worker_1"}
        assert first.target_languages == ["vi"]
        assert first.status == second.status == Status.COMPLETED
        assert sum(p.tts.calls.values()) == sum(p.translator.calls.values()) == 2
        assert not (p.session / "worker_1" / "000001_vi.wav").exists()
        assert not (p.session / "worker_0" / "000002_vi.wav").exists()


@pytest.mark.parametrize("targets", [[], ["unknown"], ["VIRTUAL_SPEAKER_01"] * 2])
async def test_invalid_recipients_do_not_allocate_sequence(targets, pipeline_factory):
    async with pipeline_factory() as p:
        with pytest.raises(FieldVoiceError):
            await p.submit(text="invalid", device_ids=targets)
        assert p.sequence == 0


async def test_registration_and_saved_identity(settings, pipeline_factory, tmp_path):
    async with pipeline_factory() as p:
        config = DeviceConfig(device_id="nguyen", display_name="응우옌", language="vi")
        await p.register_device(config, VirtualAudioOutput(tmp_path / "nguyen", timed=False))
        item = await p.submit(text="registered", device_ids=["nguyen"])
        await p.wait_idle(5)
        assert item.status == Status.COMPLETED and set(item.playbacks) == {"nguyen"}
        saved = Settings.model_validate_json(settings.model_dump_json())
        assert saved.devices[-1].display_name == "응우옌"
        with pytest.raises(ValueError):
            await p.register_device(config, VirtualAudioOutput(tmp_path / "duplicate"))
        assert len(p.outputs) == 4


async def test_registration_failure_does_not_add_receiver(pipeline_factory, tmp_path):
    async with pipeline_factory() as p:
        output = VirtualAudioOutput(tmp_path / "bad")
        output.connected = False
        with pytest.raises(FieldVoiceError):
            await p.register_device(DeviceConfig(device_id="bad", language="vi"), output)
        assert "bad" not in p.outputs
        assert not p.reconfiguring


async def test_emergency_interrupts_playing_and_pending_instructions(pipeline_factory):
    async with pipeline_factory() as p:
        for output in p.outputs.values():
            output.delay = 0.12
        first = await p.submit(text="playing")
        second = await p.submit(text="queued")
        await wait_until(lambda: len(p.playing_tasks) == 3)
        alert = await p.emergency_all()
        with pytest.raises(QueueFullError):
            await p.emergency_all()
        with pytest.raises(FieldVoiceError):
            await p.submit(text="blocked during alarm")
        await p.wait_idle(5)
        assert alert.completed
        assert all(x.status == Status.COMPLETED for x in alert.playbacks.values())
        assert first.status == second.status == Status.CANCELLED
        assert not any((p.session / d / "000002_vi.wav").exists() for d in p.outputs)
        third = await p.submit(text="after alarm")
        await p.wait_idle(5)
        assert third.status == Status.COMPLETED
        assert all(not t.done() for t in p.tasks)


async def test_alarm_bypasses_slow_ai_and_isolates_disconnection(pipeline_factory):
    async with pipeline_factory() as p:
        p.translator.delay = 10
        first = await p.submit(text="slow")
        await wait_until(lambda: bool(p.translator.calls))
        p.outputs["VIRTUAL_SPEAKER_02"].connected = False
        started = time.perf_counter()
        alert = await p.emergency_all()
        await p.wait_idle(3)
        assert time.perf_counter() - started < 3
        assert first.status == Status.CANCELLED
        assert alert.playbacks["VIRTUAL_SPEAKER_02"].status == Status.FAILED
        assert alert.playbacks["VIRTUAL_SPEAKER_01"].status == Status.COMPLETED
        assert alert.playbacks["VIRTUAL_SPEAKER_03"].status == Status.COMPLETED
        assert not p.tts.calls


async def test_shutdown_records_cancelled_alarm(pipeline_factory):
    async with pipeline_factory() as p:
        for output in p.outputs.values():
            output.fault = "hang"
        alert = await p.emergency_all()
        await wait_until(lambda: any(x.status == Status.PLAYING for x in alert.playbacks.values()))
        await p.close(drain=False)
        assert alert.completed
        assert all(x.status in TERMINAL for x in alert.playbacks.values())
        assert all(task.done() for task in p.tasks)


async def test_expired_alarm_is_not_replayed_late(pipeline_factory):
    async with pipeline_factory() as p:
        alert = await p.emergency_all()
        alert.accepted_at -= 20
        await p.wait_idle(3)
        assert all(x.status == Status.EXPIRED for x in alert.playbacks.values())
        assert not any((p.session / d / "emergency_alert.wav").exists() for d in p.outputs)
