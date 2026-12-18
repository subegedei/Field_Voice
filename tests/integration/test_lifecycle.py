import json
import subprocess
import sys

import pytest

from fieldvoice.core.exceptions import QueueFullError
from fieldvoice.core.models import Status
from fieldvoice.core.settings import ROOT, DeviceConfig


async def test_same_language_slow_device_has_independent_delivery(settings, pipeline_factory):
    settings.queue.max_output_size = 1
    settings.devices = [
        DeviceConfig(device_id="fast", language="vi"),
        DeviceConfig(device_id="slow", language="vi"),
    ]
    async with pipeline_factory() as p:
        p.outputs["slow"].delay = 0.06
        items = [await p.submit(text=f"item {i}", languages=["vi"]) for i in range(5)]
        await p.wait_idle(5)
        assert items[-1].playbacks["fast"].ended_at < items[1].playbacks["slow"].ended_at
        assert all(item.status == Status.COMPLETED for item in items)


async def test_inflight_limit_bounds_reorder_buffers(settings, pipeline_factory):
    settings.queue.max_input_size = 2
    settings.queue.max_concurrent_instructions = 1
    async with pipeline_factory() as p:
        p.outputs["VIRTUAL_SPEAKER_02"].delay = 0.15
        for i in range(3):
            await p.submit(text=f"bounded {i}")
            await p.input.join()
        assert p.input.empty()
        with pytest.raises(QueueFullError):
            await p.submit(text="must reject even though input queue is empty")
        await p.wait_idle(5)
        assert len(p.instructions) == 3


async def test_failure_while_stopping_device_does_not_kill_worker(settings, pipeline_factory):
    async with pipeline_factory() as p:
        output = p.outputs["VIRTUAL_SPEAKER_02"]
        original_stop = output.stop

        async def bad_stop():
            raise RuntimeError("Injected stop failure")

        output.stop = bad_stop
        output.fault = "start"
        first = await p.submit(text="first")
        await p.wait_idle(5)
        output.stop = original_stop
        output.fault = None
        second = await p.submit(text="second")
        await p.wait_idle(5)
        assert first.status == Status.PARTIALLY_FAILED
        assert second.status == Status.COMPLETED


async def test_retain_content_is_explicit(pipeline_factory):
    async with pipeline_factory() as p:
        p.settings.app.retain_content = True
        await p.submit(text="retain this text")
        await p.wait_idle(5)
        await p.close()
        content = json.loads((p.session / "results.json").read_text(encoding="utf-8"))
        assert content[0]["raw_text"] == "retain this text"


async def test_real_profile_audio_cleanup_without_calling_real_providers(pipeline_factory):
    async with pipeline_factory() as p:
        # Keep mock adapters, switch only the cleanup policy; never call external APIs.
        p.settings.app.mode = "software_demo"
        await p.submit(text="cleanup")
        await p.wait_idle(5)
        assert list((p.session / "cache").glob("*.wav"))
        await p.close()
        assert not list((p.session / "cache").glob("*.wav"))
        assert not (p.session / "results.json").exists()
        for device in p.outputs:
            assert not list((p.session / device).glob("*.wav"))


def test_gui_lifecycle_offscreen(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/gui_smoke.py"),
            "--output",
            str(tmp_path / "preview.png"),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Task was destroyed" not in result.stderr
    assert (tmp_path / "preview.png").is_file()
    assert (tmp_path / "preview-devices.png").is_file()


async def test_cancel_before_processing_and_invalid_targets(pipeline_factory):
    async with pipeline_factory() as p:
        item = await p.submit(text="cancel queued")
        await p.cancel_instruction(item.sequence_id)
        await p.wait_idle(5)
        assert item.status == Status.CANCELLED
        from fieldvoice.core.exceptions import FieldVoiceError

        with pytest.raises(FieldVoiceError):
            await p.submit(text="invalid", languages=[])
        with pytest.raises(FieldVoiceError):
            await p.submit(text="invalid", languages=["zz"])
