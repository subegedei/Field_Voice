import asyncio
import json
import threading

import pytest

from fieldvoice.core.exceptions import FieldVoiceError
from fieldvoice.monitoring.logger import EventLog


async def test_slow_event_disk_does_not_block_event_loop(tmp_path):
    log = EventLog(tmp_path / "events.jsonl", True, capacity=2)
    original = log.file
    entered, release = threading.Event(), threading.Event()

    class SlowFile:
        def write(self, data):
            entered.set()
            assert release.wait(3)
            original.write(data)

        def close(self):
            original.close()

    log.file = SlowFile()
    try:
        log.emit("first")
        assert await asyncio.to_thread(entered.wait, 1)
        heartbeat = asyncio.create_task(asyncio.sleep(0.005, result="responsive"))
        log.emit("second")
        log.emit("third")
        log.emit("over_capacity")
        assert await asyncio.wait_for(heartbeat, 0.2) == "responsive"
        with pytest.raises(FieldVoiceError, match="QUEUE_FULL"):
            log.check()
    finally:
        release.set()
        with pytest.raises(FieldVoiceError, match="QUEUE_FULL"):
            await asyncio.to_thread(log.close)
    assert not log._worker.is_alive()
    assert [
        json.loads(x)["event_type"] for x in (tmp_path / "events.jsonl").read_text().splitlines()
    ] == ["first", "second", "third"]


async def test_log_write_failure_is_explicit_and_worker_joins(tmp_path):
    log = EventLog(tmp_path / "events.jsonl", False)
    original = log.file

    class BrokenFile:
        def write(self, data):
            raise OSError("private filesystem details")

        def close(self):
            original.close()

    log.file = BrokenFile()
    log.emit("failure")
    with pytest.raises(FieldVoiceError, match="WRITE_FAILED:OSError") as exc:
        await asyncio.to_thread(log.close)
    assert "private" not in str(exc.value)
    assert not log._worker.is_alive()
