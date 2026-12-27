from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from uuid import uuid4


class Status(StrEnum):
    RECEIVED = "RECEIVED"
    QUEUED = "QUEUED"
    TRANSCRIBING = "TRANSCRIBING"
    CORRECTING = "CORRECTING"
    TRANSLATING = "TRANSLATING"
    SYNTHESIZING = "SYNTHESIZING"
    WAITING_FOR_PLAYBACK = "WAITING_FOR_PLAYBACK"
    PLAYING = "PLAYING"
    COMPLETED = "COMPLETED"
    PARTIALLY_FAILED = "PARTIALLY_FAILED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


TERMINAL = {
    Status.COMPLETED,
    Status.PARTIALLY_FAILED,
    Status.FAILED,
    Status.CANCELLED,
    Status.EXPIRED,
}


@dataclass
class LanguageResult:
    instruction_id: str
    sequence_id: int
    language: str
    translated_text: str | None = None
    audio_path: Path | None = None
    status: Status = Status.QUEUED
    error_message: str | None = None
    translation_latency_ms: float = 0
    tts_latency_ms: float = 0
    ready_at: float = 0


@dataclass
class PlaybackResult:
    device_id: str
    language: str
    status: Status = Status.QUEUED
    error_message: str | None = None
    queued_at: float = field(default_factory=time.perf_counter)
    started_at: float | None = None
    ended_at: float | None = None


@dataclass
class EmergencyAlert:
    alert_id: str = field(default_factory=lambda: uuid4().hex)
    accepted_at: float = field(default_factory=time.perf_counter)
    playbacks: dict[str, PlaybackResult] = field(default_factory=dict)

    @property
    def completed(self) -> bool:
        return all(p.status in TERMINAL for p in self.playbacks.values())


@dataclass
class Instruction:
    sequence_id: int
    manager_id: str
    source_type: str
    target_languages: list[str]
    instruction_id: str = field(default_factory=lambda: uuid4().hex)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    source_language: str = "ko"
    audio_path: Path | None = None
    raw_text: str | None = None
    corrected_text: str | None = None
    priority: int = 2
    status: Status = Status.RECEIVED
    expires_at: datetime | None = None
    accepted_at: float = field(default_factory=time.perf_counter)
    deadline: float = float("inf")
    completed_at: float | None = None
    recording_ended_at: float | None = None
    languages: dict[str, LanguageResult] = field(default_factory=dict)
    playbacks: dict[str, PlaybackResult] = field(default_factory=dict)
    changes: list[dict[str, str]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def expired(self) -> bool:
        return time.perf_counter() >= self.deadline

    def transition(self, status: Status) -> None:
        if self.status in TERMINAL and status != self.status:
            raise ValueError(f"Terminal instruction cannot transition: {self.status} -> {status}")
        self.status = status
