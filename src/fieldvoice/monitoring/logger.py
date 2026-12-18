from __future__ import annotations

import json
import queue
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

from fieldvoice.core.exceptions import FieldVoiceError
from fieldvoice.core.models import Instruction


class EventLog:
    def __init__(self, path: Path, mock: bool, capacity: int = 10000):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.file = path.open("x", encoding="utf-8", buffering=1)
        self.mock = mock
        self.origin = time.perf_counter()
        self.events: list[dict] = []
        self.error: str | None = None
        self.pending: queue.Queue = queue.Queue(capacity)
        self._condition = threading.Condition()
        self._submitted = 0
        self._finished = 0
        self._closed = False
        self._worker = threading.Thread(
            target=self._write, name="fieldvoice-event-log", daemon=True
        )
        self._worker.start()

    def _write(self) -> None:
        try:
            while True:
                item = self.pending.get()
                if item is None:
                    return
                try:
                    self.file.write(json.dumps(item, ensure_ascii=False) + "\n")
                except Exception as exc:
                    self.error = f"EVENT_LOG_WRITE_FAILED:{type(exc).__name__}"
                finally:
                    with self._condition:
                        self._finished += 1
                        self._condition.notify_all()
                    self.pending.task_done()
        finally:
            try:
                self.file.close()
            except Exception as exc:
                self.error = f"EVENT_LOG_CLOSE_FAILED:{type(exc).__name__}"

    def check(self) -> None:
        if self.error:
            raise FieldVoiceError(self.error)

    def flush(self, timeout: float = 5) -> None:
        with self._condition:
            target = self._submitted
            if not self._condition.wait_for(lambda: self._finished >= target, timeout=timeout):
                self.error = "EVENT_LOG_FLUSH_TIMEOUT"
        self.check()

    def emit(self, event: str, instruction: Instruction | None = None, **fields) -> None:
        item = {
            "timestamp": datetime.now(UTC).isoformat(),
            "monotonic": time.perf_counter(),
            "event_type": event,
            "instruction_id": instruction.instruction_id if instruction else None,
            "sequence_id": instruction.sequence_id if instruction else None,
            "manager_id": instruction.manager_id if instruction else None,
            "language": None,
            "device_id": None,
            "duration_ms": None,
            "status": str(instruction.status) if instruction else None,
            "error_code": None,
            "mock": self.mock,
            **fields,
        }
        # A bounded GUI/event inspection ring; complete stream remains in JSONL.
        self.events.append(item)
        if len(self.events) > 10000:
            del self.events[:1000]
        if self._closed:
            self.error = "EVENT_LOG_CLOSED"
            return
        try:
            self.pending.put_nowait(item)
            self._submitted += 1
        except queue.Full:
            # Keep the terminal state observable; reject subsequent admission and
            # report recording failure from flush/close rather than killing a worker.
            self.error = "EVENT_LOG_QUEUE_FULL"

    def close(self) -> None:
        if self._closed:
            self.check()
            return
        try:
            self.flush()
        finally:
            self._closed = True
            try:
                self.pending.put(None, timeout=5)
            except queue.Full:
                self.error = "EVENT_LOG_CLOSE_TIMEOUT"
            self._worker.join(timeout=5)
            if self._worker.is_alive():
                self.error = "EVENT_LOG_CLOSE_TIMEOUT"
        self.check()
