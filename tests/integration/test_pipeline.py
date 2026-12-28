import asyncio
import hashlib
import json
import time

import numpy as np
import pytest
import soundfile as sf

from fieldvoice.audio.audio_converter import write_tone
from fieldvoice.core.exceptions import QueueFullError
from fieldvoice.core.models import Status
from fieldvoice.core.settings import DeviceConfig


def starts(pipeline, device):
    return [
        e["sequence_id"]
        for e in pipeline.log.events
        if e["event_type"] == "playback_started" and e["device_id"] == device
    ]


async def test_001_basic_three_language_pipeline(pipeline_factory):
    async with pipeline_factory() as p:
        item = await p.submit(text="안전모를 착용해 주세요.")
        await p.wait_idle(5)
        assert item.status == Status.COMPLETED
        assert set(item.languages) == {"vi", "th", "ne"}
        for device, playback in item.playbacks.items():
            path = p.session / device / f"000001_{playback.language}.wav"
            assert sf.info(path).frames > 0


async def test_002_ten_consecutive_in_order(pipeline_factory):
    async with pipeline_factory() as p:
        for i in range(10):
            await p.submit(text=f"instruction {i}")
        await p.wait_idle(5)
        for device in p.outputs:
            assert starts(p, device) == list(range(1, 11))


async def test_003_inverted_processing_completion(settings, pipeline_factory):
    settings.queue.max_concurrent_translations = 9
    async with pipeline_factory() as p:
        p.translator.delays = {"one": 0.09, "two": 0.04, "three": 0.01}
        for text in ("one", "two", "three"):
            await p.submit(text=text)
        await p.wait_idle(5)
        completions = [
            e["sequence_id"]
            for e in p.log.events
            if e["event_type"] == "translation_completed" and e["language"] == "vi"
        ]
        assert completions.index(3) < completions.index(1)
        for device in p.outputs:
            assert starts(p, device) == [1, 2, 3]


async def test_004_concurrent_managers(pipeline_factory):
    async with pipeline_factory() as p:

        async def manager(name):
            for i in range(10):
                await p.submit(text=f"{name} {i}", manager_id=name)
                await asyncio.sleep(0)

        await asyncio.gather(*(manager(name) for name in "ABC"))
        await p.wait_idle(10)
        assert len(p.instructions) == len(set(p.instructions)) == 30
        assert all(i.status == Status.COMPLETED for i in p.instructions.values())
        for device in p.outputs:
            assert starts(p, device) == list(range(1, 31))


async def test_005_language_tasks_are_parallel(pipeline_factory):
    async with pipeline_factory() as p:
        p.translator.delay = 0.04
        await p.submit(text="parallel")
        await p.wait_idle(5)
        events = p.log.events
        started = [e["monotonic"] for e in events if e["event_type"] == "translation_started"]
        ended = [e["monotonic"] for e in events if e["event_type"] == "translation_completed"]
        assert len(started) == 3 and max(started) < min(ended)


async def test_006_same_device_no_overlap(settings, pipeline_factory):
    settings.simulation.playback_mode = "timed"
    async with pipeline_factory() as p:
        items = [await p.submit(text=f"item {i}") for i in range(10)]
        await p.wait_idle(10)
        for device in p.outputs:
            rows = [item.playbacks[device] for item in items]
            assert all(a.ended_at <= b.started_at for a, b in zip(rows, rows[1:], strict=False))


async def test_007_different_devices_overlap(settings, pipeline_factory):
    settings.simulation.playback_mode = "timed"
    settings.simulation.tone_seconds = 0.08
    async with pipeline_factory() as p:
        item = await p.submit(text="simultaneous")
        await p.wait_idle(5)
        rows = list(item.playbacks.values())
        assert max(r.started_at for r in rows) < min(r.ended_at for r in rows)


async def test_008_language_failure_does_not_block_next(pipeline_factory):
    async with pipeline_factory() as p:
        p.translator.fail_languages = {"th"}
        first = await p.submit(text="first")
        await p.wait_idle(5)
        assert first.status == Status.PARTIALLY_FAILED
        assert first.languages["vi"].status == Status.COMPLETED
        p.translator.fail_languages.clear()
        second = await p.submit(text="second")
        await p.wait_idle(5)
        assert second.status == Status.COMPLETED
        assert starts(p, "VIRTUAL_SPEAKER_02") == [2]


async def test_009_tts_timeout_and_retry_limit(settings, pipeline_factory):
    settings.timeout.tts_seconds = 0.1
    async with pipeline_factory() as p:
        p.tts.delays["th"] = 1
        item = await p.submit(text="timeout")
        await p.wait_idle(5)
        assert item.status == Status.PARTIALLY_FAILED
        assert item.languages["th"].status == Status.FAILED
        assert sum(count for (_, lang), count in p.tts.calls.items() if lang == "th") == 3


async def test_010_disconnect_mid_playback(settings, pipeline_factory):
    settings.simulation.playback_mode = "timed"
    settings.simulation.tone_seconds = 0.1
    async with pipeline_factory() as p:
        item = await p.submit(text="disconnect")
        async with asyncio.timeout(5):
            while item.playbacks["VIRTUAL_SPEAKER_02"].status != Status.PLAYING:  # noqa: ASYNC110
                await asyncio.sleep(0.002)
        p.outputs["VIRTUAL_SPEAKER_02"].connected = False
        await p.wait_idle(5)
        assert item.status == Status.PARTIALLY_FAILED
        assert item.playbacks["VIRTUAL_SPEAKER_02"].status == Status.FAILED


async def test_011_reconnect_no_stale_replay(pipeline_factory):
    async with pipeline_factory() as p:
        output = p.outputs["VIRTUAL_SPEAKER_02"]
        output.connected = False
        old = await p.submit(text="old")
        await p.wait_idle(5)
        output.connected = True
        await output.open()
        new = await p.submit(text="new")
        await p.wait_idle(5)
        assert old.status == Status.PARTIALLY_FAILED and new.status == Status.COMPLETED
        assert not (output.folder / "000001_th.wav").exists()
        assert (output.folder / "000002_th.wav").exists()


async def test_012_queue_saturation_rejects_explicitly(settings, pipeline_factory):
    settings.queue.max_input_size = 2
    async with pipeline_factory() as p:
        await p.submit(text="1")
        await p.submit(text="2")
        with pytest.raises(QueueFullError):
            await p.submit(text="3")
        await p.wait_idle(5)
        assert len(p.instructions) == 2
        assert any(e["event_type"] == "instruction_rejected" for e in p.log.events)


async def test_013_ten_devices_one_language_shared_tts(settings, pipeline_factory):
    settings.devices = [DeviceConfig(device_id=f"speaker_{i}", language="vi") for i in range(10)]
    async with pipeline_factory() as p:
        item = await p.submit(text="shared", languages=["vi"])
        await p.wait_idle(5)
        assert item.status == Status.COMPLETED
        assert sum(p.translator.calls.values()) == sum(p.tts.calls.values()) == 1
        digests = {
            hashlib.sha256((p.session / device / "000001_vi.wav").read_bytes()).hexdigest()
            for device in p.outputs
        }
        assert len(digests) == 1


async def test_014_priority_bypasses_unready_normal(settings, pipeline_factory):
    settings.queue.priority_enabled = True
    settings.queue.max_concurrent_translations = 9
    async with pipeline_factory() as p:
        p.translator.delays["slow"] = 0.1
        await p.submit(text="slow")
        await p.submit(text="urgent", priority=0)
        await p.wait_idle(5)
        for device in p.outputs:
            assert starts(p, device) == [2, 1]


async def test_015_shutdown_cancels_work_and_workers(pipeline_factory):
    async with pipeline_factory() as p:
        p.translator.delay = 2
        for i in range(10):
            await p.submit(text=f"pending {i}")
        await asyncio.sleep(0.01)
        await p.close(drain=False)
        assert all(task.done() for task in p.tasks)
        assert not p.processing
        assert all(item.status == Status.CANCELLED for item in p.instructions.values())
        assert all(not output.is_open for output in p.outputs.values())


async def test_016_target_membership_skips_non_target_sequence(pipeline_factory):
    async with pipeline_factory() as p:
        await p.submit(text="Vietnamese only", languages=["vi"])
        item = await p.submit(text="everyone")
        await p.wait_idle(5)
        assert item.status == Status.COMPLETED
        assert starts(p, "VIRTUAL_SPEAKER_02") == [2]


async def test_017_offline_no_api_or_model(monkeypatch, pipeline_factory):
    import socket

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    def denied(*args, **kwargs):
        raise AssertionError("Network access is forbidden in FULL_MOCK")

    monkeypatch.setattr(socket, "create_connection", denied)
    async with pipeline_factory() as p:
        item = await p.submit(text="offline")
        await p.wait_idle(5)
        assert item.status == Status.COMPLETED


async def test_018_device_files_match_language_tones(pipeline_factory):
    async with pipeline_factory() as p:
        item = await p.submit(text="language routing")
        await p.wait_idle(5)
        for device, playback in item.playbacks.items():
            path = p.session / device / f"000001_{playback.language}.wav"
            samples, rate = sf.read(path)
            peak = np.fft.rfftfreq(len(samples), 1 / rate)[np.argmax(abs(np.fft.rfft(samples)))]
            assert abs(peak - {"vi": 440, "th": 660, "ne": 880}[playback.language]) < 45


async def test_file_input_and_normalized_copy_cleanup(pipeline_factory, tmp_path):
    path = write_tone(tmp_path / "speech_fixture.wav", 440, 0.4)
    path.with_suffix(".mock.json").write_text(
        json.dumps(
            {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "text": "안전모를 착용해 주세요.",
            }
        ),
        encoding="utf-8",
    )
    async with pipeline_factory() as p:
        item = await p.submit(audio_path=path)
        await p.wait_idle(5)
        assert item.status == Status.COMPLETED
        await p.close()
        assert not list((p.session / "inputs").glob("*.wav"))
    assert path.exists()  # Never delete the user's source file.


async def test_expiry_releases_following_sequence(settings, pipeline_factory):
    normal_ttl = settings.timeout.instruction_ttl_seconds
    settings.timeout.instruction_ttl_seconds = 0.04
    async with pipeline_factory() as p:
        p.translator.delays["expired"] = 0.2
        expired = await p.submit(text="expired")
        await p.wait_idle(5)
        assert expired.status == Status.EXPIRED
        # Only the first instruction should expire. Disk speed varies across laptops.
        p.settings.timeout.instruction_ttl_seconds = normal_ttl
        next_item = await p.submit(text="next")
        await p.wait_idle(5)
        assert next_item.status == Status.COMPLETED


async def test_cancel_releases_following_sequence(pipeline_factory):
    async with pipeline_factory() as p:
        p.translator.delays["cancel"] = 1
        first = await p.submit(text="cancel")
        second = await p.submit(text="next")
        await asyncio.sleep(0.01)
        await p.cancel_instruction(first.sequence_id)
        await p.wait_idle(5)
        assert first.status == Status.CANCELLED and second.status == Status.COMPLETED


async def test_slow_device_does_not_stall_other_devices(settings, pipeline_factory):
    settings.queue.max_output_size = 1
    async with pipeline_factory() as p:
        p.outputs["VIRTUAL_SPEAKER_02"].delay = 0.05
        items = [await p.submit(text=f"slow device {i}") for i in range(4)]
        await p.wait_idle(5)
        assert items[-1].playbacks["VIRTUAL_SPEAKER_01"].ended_at < (
            items[-1].playbacks["VIRTUAL_SPEAKER_02"].ended_at
        )


async def test_transient_retry_and_permanent_no_retry(pipeline_factory):
    async with pipeline_factory() as p:
        p.translator.transient_failures = 1
        first = await p.submit(text="retry", languages=["vi"])
        await p.wait_idle(5)
        assert first.status == Status.COMPLETED
        assert p.translator.calls[("retry", "vi")] == 2
        p.translator.fail_languages = {"vi"}
        second = await p.submit(text="permanent", languages=["vi"])
        await p.wait_idle(5)
        assert second.status == Status.FAILED
        assert p.translator.calls[("permanent", "vi")] == 1


async def test_hung_output_times_out(settings, pipeline_factory, monkeypatch):
    settings.timeout.playback_seconds = 0.03
    async with pipeline_factory() as p:
        # Isolate the timeout contract from filesystem/thread scheduling latency.
        async def healthy_play(audio_path):
            return None

        for device in ("VIRTUAL_SPEAKER_01", "VIRTUAL_SPEAKER_03"):
            monkeypatch.setattr(p.outputs[device], "play", healthy_play)
        p.outputs["VIRTUAL_SPEAKER_02"].fault = "hang"
        item = await p.submit(text="hung output")
        await p.wait_idle(5)
        assert item.status == Status.PARTIALLY_FAILED
        assert item.playbacks["VIRTUAL_SPEAKER_02"].status == Status.FAILED
        assert item.playbacks["VIRTUAL_SPEAKER_01"].status == Status.COMPLETED
        assert item.playbacks["VIRTUAL_SPEAKER_03"].status == Status.COMPLETED


async def test_input_queue_wait_expiry(settings, pipeline_factory):
    settings.queue.max_concurrent_instructions = 1
    async with pipeline_factory() as p:
        p.translator.delay = 0.08
        await p.submit(text="blocking")
        expired = await p.submit(text="queued")
        expired.deadline = time.perf_counter() + 0.01
        await p.wait_idle(5)
        assert expired.status == Status.EXPIRED


async def test_logs_do_not_store_instruction_content(pipeline_factory):
    async with pipeline_factory() as p:
        await p.submit(text="PRIVATE_CONTENT_7329")
        await p.wait_idle(5)
        assert "PRIVATE_CONTENT_7329" not in (p.session / "event_log.jsonl").read_text()
