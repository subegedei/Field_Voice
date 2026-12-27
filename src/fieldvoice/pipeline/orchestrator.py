from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Awaitable, Callable
from datetime import timedelta
from pathlib import Path
from typing import TypeVar

from fieldvoice.audio.audio_converter import normalize_wav, write_tone
from fieldvoice.audio.noise_reduction import preprocess_wav
from fieldvoice.core.exceptions import (
    FieldVoiceError,
    PermanentProviderError,
    QueueFullError,
    TransientProviderError,
)
from fieldvoice.core.interfaces import AudioOutput, STTProvider, TranslationProvider, TTSProvider
from fieldvoice.core.models import (
    TERMINAL,
    EmergencyAlert,
    Instruction,
    LanguageResult,
    PlaybackResult,
    Status,
)
from fieldvoice.core.settings import DeviceConfig, Settings
from fieldvoice.monitoring.logger import EventLog
from fieldvoice.pipeline.reorder_buffer import ReorderBuffer
from fieldvoice.translation.terminology import Terminology

T = TypeVar("T")


class Pipeline:
    def __init__(
        self,
        settings: Settings,
        session: Path,
        stt: STTProvider,
        translator: TranslationProvider,
        tts: TTSProvider,
        outputs: dict[str, AudioOutput],
    ):
        self.settings = settings
        self.session = session
        self.session.mkdir(parents=True, exist_ok=True)
        self.stt, self.translator, self.tts = stt, translator, tts
        self.outputs = outputs
        self.output_locks = {device: asyncio.Lock() for device in outputs}
        self.terminology = Terminology()
        self.log = EventLog(session / "event_log.jsonl", settings.app.mode == "full_mock")
        self.input: asyncio.Queue[Instruction] = asyncio.Queue(settings.queue.max_input_size)
        self.output_queues: dict[str, asyncio.PriorityQueue] = {
            d: asyncio.PriorityQueue(settings.queue.max_output_size) for d in outputs
        }
        self.buffers = {
            lang: ReorderBuffer(settings.queue.priority_enabled)
            for lang in settings.languages.targets
        }
        self.device_buffers = {
            device: ReorderBuffer(settings.queue.priority_enabled) for device in outputs
        }
        self.instructions: dict[int, Instruction] = {}
        self.done: dict[int, asyncio.Event] = {}
        self.dispatched: set[tuple[int, str]] = set()
        self.cancelled: set[int] = set()
        self.tasks: list[asyncio.Task] = []
        self.processing: dict[int, asyncio.Task] = {}
        self.sequence = 0
        self.accepting = False
        self.closed = False
        self.queue_high_water = {"input": 0, **{d: 0 for d in outputs}}
        self.stt_sem = asyncio.Semaphore(settings.queue.max_concurrent_stt)
        self.translation_sem = asyncio.Semaphore(settings.queue.max_concurrent_translations)
        self.tts_sem = asyncio.Semaphore(settings.queue.max_concurrent_tts)
        self.emergencies: list[EmergencyAlert] = []
        self.alarm_generation = 0
        self.alarm_path = session / "cache" / "emergency_alert.wav"
        self.alarm_queues = {d: asyncio.Queue(maxsize=1) for d in outputs}
        self.playback_wake = {d: asyncio.Event() for d in outputs}
        self.playing_tasks: dict[str, asyncio.Task] = {}
        self.registration_lock = asyncio.Lock()
        self.reconfiguring = False

    async def start(self) -> None:
        if self.closed or self.tasks:
            raise FieldVoiceError("Pipeline already started or closed")
        await asyncio.to_thread(write_tone, self.alarm_path, 880, 1.2, 3)
        for device, output in self.outputs.items():
            try:
                await asyncio.wait_for(output.open(), self.settings.timeout.playback_seconds)
            except Exception as exc:
                self.log.emit(
                    "device_disconnected", device_id=device, error_code=type(exc).__name__
                )
        self.tasks = [
            asyncio.create_task(self._input_worker(), name=f"input-{n}")
            for n in range(self.settings.queue.max_concurrent_instructions)
        ]
        self.tasks += [
            asyncio.create_task(self._dispatch(lang), name=f"dispatch-{lang}")
            for lang in self.buffers
        ]
        self.tasks += [
            asyncio.create_task(self._device_dispatch(device), name=f"route-{device}")
            for device in self.outputs
        ]
        self.tasks += [
            asyncio.create_task(self._playback(device), name=f"play-{device}")
            for device in self.outputs
        ]
        self.accepting = True
        self.log.emit("session_started", mode=self.settings.app.mode)

    async def submit(
        self,
        text: str | None = None,
        audio_path: Path | None = None,
        manager_id: str = "manager_01",
        languages: list[str] | None = None,
        priority: int = 2,
        recording_ended_at: float | None = None,
        device_ids: list[str] | None = None,
    ) -> Instruction:
        if not self.accepting:
            raise FieldVoiceError("Pipeline is not accepting instructions")
        self.log.check()
        if self.reconfiguring or any(not a.completed for a in self.emergencies):
            raise FieldVoiceError("장치 등록 또는 긴급 경보가 진행 중입니다. 완료 후 전송하세요.")
        if (text is None) == (audio_path is None):
            raise FieldVoiceError("Choose exactly one input: text or WAV")
        if text is not None and (not text.strip() or len(text) > 4000):
            raise FieldVoiceError("Text must contain 1–4000 characters")
        selected = None if device_ids is None else list(device_ids)
        if selected is not None and (
            not selected
            or len(set(selected)) != len(selected)
            or not set(selected) <= self.outputs.keys()
        ):
            raise FieldVoiceError("수신자를 한 명 이상 선택하고 장치 등록을 확인하세요.")
        selected_languages = {
            d.language
            for d in self.settings.devices
            if selected is not None and d.device_id in selected
        }
        targets = list(
            languages
            if languages is not None
            else [lang for lang in self.settings.languages.targets if lang in selected_languages]
            if selected is not None
            else self.settings.languages.targets
        )
        if selected is not None and selected_languages != set(targets):
            raise FieldVoiceError("Selected devices and target languages do not match")
        if (
            not targets
            or len(set(targets)) != len(targets)
            or not set(targets) <= self.buffers.keys()
        ):
            raise FieldVoiceError("Invalid target languages")
        if priority not in (0, 1, 2):
            raise FieldVoiceError("Priority must be 0, 1, or 2")
        inflight_limit = (
            self.settings.queue.max_input_size + self.settings.queue.max_concurrent_instructions
        )
        if (
            self.input.full()
            or sum(i.status not in TERMINAL for i in self.instructions.values()) >= inflight_limit
        ):
            self.log.emit("instruction_rejected", error_code="INPUT_QUEUE_FULL")
            raise QueueFullError("Input queue full; instruction was not accepted")
        # No await across capacity check, ID allocation, membership registration and enqueue.
        # All submissions run on the same event loop, including GUI submissions.
        self.sequence += 1
        item = Instruction(
            self.sequence,
            manager_id,
            "text" if text is not None else "file",
            targets,
            raw_text=text.strip() if text is not None else None,
            audio_path=audio_path,
            priority=priority,
            source_language=self.settings.languages.source,
            recording_ended_at=recording_ended_at,
        )
        ttl = self.settings.timeout.instruction_ttl_seconds
        item.deadline = item.accepted_at + ttl
        item.expires_at = item.created_at + timedelta(seconds=ttl)
        for lang in targets:
            item.languages[lang] = LanguageResult(item.instruction_id, item.sequence_id, lang)
            self.buffers[lang].register(item.sequence_id, priority)
        for device in self.settings.devices:
            if device.language in targets and (selected is None or device.device_id in selected):
                item.playbacks[device.device_id] = PlaybackResult(device.device_id, device.language)
                self.device_buffers[device.device_id].register(item.sequence_id, priority)
        self.instructions[item.sequence_id] = item
        self.done[item.sequence_id] = asyncio.Event()
        self.log.emit("instruction_received", item)
        item.transition(Status.QUEUED)
        self.input.put_nowait(item)
        self.queue_high_water["input"] = max(self.queue_high_water["input"], self.input.qsize())
        self.log.emit("instruction_queued", item)
        self._prune_history()
        return item

    async def register_device(self, config: DeviceConfig, output: AudioOutput) -> None:
        """Add an explicitly mapped receiver while idle; preserve one worker per device."""
        async with self.registration_lock:
            if (
                not self.accepting
                or any(i.status not in TERMINAL for i in self.instructions.values())
                or any(not a.completed for a in self.emergencies)
            ):
                raise FieldVoiceError("모든 지시와 경보가 끝난 뒤 기기를 등록하세요.")
            data = self.settings.model_dump(mode="json")
            data["devices"].append(config.model_dump(mode="json"))
            validated = Settings.model_validate(data)
            self.reconfiguring = True
            try:
                await asyncio.wait_for(output.open(), self.settings.timeout.playback_seconds)
                if not self.accepting:
                    raise FieldVoiceError("Pipeline is closing")
            except BaseException:
                await asyncio.wait_for(output.close(), 5)
                raise
            finally:
                self.reconfiguring = False
            device = config.device_id
            self.settings.devices = validated.devices
            self.outputs[device] = output
            self.output_locks[device] = asyncio.Lock()
            self.output_queues[device] = asyncio.PriorityQueue(self.settings.queue.max_output_size)
            self.device_buffers[device] = ReorderBuffer(self.settings.queue.priority_enabled)
            self.alarm_queues[device] = asyncio.Queue(maxsize=1)
            self.playback_wake[device] = asyncio.Event()
            self.queue_high_water[device] = 0
            self.tasks.extend(
                [
                    asyncio.create_task(self._device_dispatch(device), name=f"route-{device}"),
                    asyncio.create_task(self._playback(device), name=f"play-{device}"),
                ]
            )
            self.log.emit("device_registered", device_id=device, language=config.language)

    async def emergency_all(self) -> EmergencyAlert:
        """Bounded local alarm, bypassing AI and reorder buffers. Not a certified alarm."""
        if not self.accepting or self.reconfiguring or not self.outputs:
            raise FieldVoiceError("경보를 보낼 등록 장치와 실행 상태를 확인하세요.")
        self.log.check()
        if any(not a.completed for a in self.emergencies):
            raise QueueFullError("전체 긴급 경보가 이미 진행 중입니다.")
        if any(q.full() for q in self.alarm_queues.values()):
            raise QueueFullError("Emergency alert queue full")
        alert = EmergencyAlert(
            playbacks={
                d.device_id: PlaybackResult(d.device_id, d.language) for d in self.settings.devices
            }
        )
        # Atomic admission: all receivers, cancellation and enqueue before the first yield.
        self.alarm_generation += 1
        self.emergencies = self.emergencies[-99:] + [alert]
        for sequence, item in self.instructions.items():
            if item.status not in TERMINAL:
                self.cancelled.add(sequence)
                item.errors.append("Cancelled by emergency alert")
                self.log.emit("instruction_interrupted_by_alarm", item, alert_id=alert.alert_id)
                if sequence in self.processing:
                    self.processing[sequence].cancel()
        for task in self.playing_tasks.values():
            task.cancel()
        for device in self.outputs:
            self.alarm_queues[device].put_nowait(alert)
            self.playback_wake[device].set()
        self.log.emit("emergency_requested", alert_id=alert.alert_id)
        return alert

    def _prune_history(self) -> None:
        # Retain at most 1000 completed records in memory; never evict active work.
        completed = [s for s, i in self.instructions.items() if i.status in TERMINAL]
        for sequence in completed[:-1000]:
            self.instructions.pop(sequence)
            self.done.pop(sequence)
            self.cancelled.discard(sequence)
            for lang in self.buffers:
                self.dispatched.discard((sequence, lang))

    def _guard(self, item: Instruction) -> None:
        if item.sequence_id in self.cancelled:
            raise asyncio.CancelledError
        if item.expired:
            raise TimeoutError("Instruction expired")

    async def _request(
        self,
        item: Instruction,
        call: Callable[[], Awaitable[T]],
        semaphore: asyncio.Semaphore,
        timeout: float,
    ) -> T:
        for attempt in range(self.settings.retry.max_attempts):
            self._guard(item)
            try:
                async with asyncio.timeout(max(0.001, item.deadline - time.perf_counter())):
                    async with semaphore:
                        self._guard(item)
                        return await asyncio.wait_for(call(), timeout)
            except (TransientProviderError, TimeoutError) as exc:
                if attempt + 1 == self.settings.retry.max_attempts or item.expired:
                    raise
                self.log.emit(
                    "provider_retry", item, attempt=attempt + 1, error_code=type(exc).__name__
                )
                await asyncio.sleep(
                    min(
                        self.settings.retry.initial_delay_seconds * 2**attempt,
                        max(0, item.deadline - time.perf_counter()),
                    )
                )
        raise AssertionError("Unreachable")

    async def _input_worker(self) -> None:
        while True:
            item = await self.input.get()
            task = asyncio.create_task(self._process(item))
            self.processing[item.sequence_id] = task
            try:
                await task
            except asyncio.CancelledError:
                self._fail_unready(item, Status.CANCELLED, "Cancelled")
                if asyncio.current_task().cancelling():
                    raise
            except Exception as exc:
                self._fail_unready(
                    item, Status.EXPIRED if item.expired else Status.FAILED, type(exc).__name__
                )
            finally:
                self.processing.pop(item.sequence_id, None)
                self.input.task_done()

    def _fail_unready(self, item: Instruction, status: Status, error: str) -> None:
        for lang, result in item.languages.items():
            if result.ready_at == 0:
                result.status, result.error_message = status, error
                result.ready_at = time.perf_counter()
                self.buffers[lang].complete(item.sequence_id, None)
        item.errors.append(error)
        self.log.emit("instruction_processing_failed", item, error_code=error)

    async def _process(self, item: Instruction) -> None:
        self._guard(item)
        self.log.emit(
            "input_processing_started",
            item,
            duration_ms=(time.perf_counter() - item.accepted_at) * 1000,
        )
        if item.audio_path is not None:
            item.transition(Status.TRANSCRIBING)
            self.log.emit("stt_started", item)
            started = time.perf_counter()
            original = item.audio_path
            normalized = self.session / "inputs" / f"{item.sequence_id:06d}.wav"
            await asyncio.to_thread(
                normalize_wav, original, normalized, self.settings.audio.max_recording_seconds
            )
            # Mock provider resolves the original fixture checksum, real STT uses normalized WAV.
            stt_path = original if self.settings.app.mode == "full_mock" else normalized
            if self.settings.audio.noise_reduction.enabled:
                if self.settings.app.mode == "full_mock":
                    self.log.emit("noise_reduction_skipped", item, error_code="MOCK_FIXTURE_INPUT")
                else:
                    self.log.emit("noise_reduction_started", item)
                    noise_started = time.perf_counter()
                    filtered = self.session / "inputs" / f"{item.sequence_id:06d}_denoised.wav"
                    stt_path = await self._request(
                        item,
                        lambda: asyncio.to_thread(
                            preprocess_wav,
                            normalized,
                            filtered,
                            self.settings.audio.noise_reduction,
                            self.settings.audio.max_recording_seconds,
                        ),
                        self.stt_sem,
                        self.settings.timeout.stt_seconds,
                    )
                    self.log.emit(
                        "noise_reduction_completed",
                        item,
                        duration_ms=(time.perf_counter() - noise_started) * 1000,
                        algorithm="spectral_subtraction",
                    )
            item.raw_text = await self._request(
                item,
                lambda: self.stt.transcribe(stt_path),
                self.stt_sem,
                self.settings.timeout.stt_seconds,
            )
            if not item.raw_text.strip():
                raise PermanentProviderError("STT returned empty text")
            self.log.emit("stt_completed", item, duration_ms=(time.perf_counter() - started) * 1000)
        self._guard(item)
        item.transition(Status.CORRECTING)
        started = time.perf_counter()
        item.corrected_text, item.changes = self.terminology.correct(item.raw_text or "")
        self.log.emit(
            "correction_completed",
            item,
            duration_ms=(time.perf_counter() - started) * 1000,
            change_count=len(item.changes),
        )
        item.transition(Status.TRANSLATING)
        await asyncio.gather(*(self._language(item, lang) for lang in item.target_languages))

    async def _language(self, item: Instruction, language: str) -> None:
        result = item.languages[language]
        try:
            result.status = Status.TRANSLATING
            self.log.emit("translation_started", item, language=language)
            started = time.perf_counter()
            text = item.corrected_text or ""
            result.translated_text = await self._request(
                item,
                lambda: self.translator.translate(
                    text, item.source_language, language, self.terminology.for_text(text)
                ),
                self.translation_sem,
                self.settings.timeout.translation_seconds,
            )
            if not result.translated_text.strip():
                raise PermanentProviderError("Translation returned empty text")
            result.translation_latency_ms = (time.perf_counter() - started) * 1000
            self.log.emit(
                "translation_completed",
                item,
                language=language,
                duration_ms=result.translation_latency_ms,
            )
            self._guard(item)
            result.status = Status.SYNTHESIZING
            self._refresh_stage(item)
            self.log.emit("tts_started", item, language=language)
            started = time.perf_counter()
            destination = self.session / "cache" / f"{item.sequence_id:06d}_{language}.wav"
            result.audio_path = await self._request(
                item,
                lambda: self.tts.synthesize(result.translated_text, language, destination),
                self.tts_sem,
                self.settings.timeout.tts_seconds,
            )
            result.tts_latency_ms = (time.perf_counter() - started) * 1000
            self.log.emit(
                "tts_completed", item, language=language, duration_ms=result.tts_latency_ms
            )
            self._guard(item)
            result.status = Status.WAITING_FOR_PLAYBACK
        except asyncio.CancelledError:
            result.status, result.error_message = Status.CANCELLED, "Cancelled"
            raise
        except Exception as exc:
            result.status = Status.EXPIRED if item.expired else Status.FAILED
            result.error_message = type(exc).__name__
            self.log.emit("language_failed", item, language=language, error_code=type(exc).__name__)
        finally:
            if result.ready_at == 0:
                self._refresh_stage(item)
                result.ready_at = time.perf_counter()
                ready = result if result.status == Status.WAITING_FOR_PLAYBACK else None
                self.buffers[language].complete(item.sequence_id, ready)
                self.log.emit("reorder_buffer_wait", item, language=language)

    async def _dispatch(self, language: str) -> None:
        while True:
            sequence, result = await self.buffers[language].next()
            item = self.instructions[sequence]
            self.log.emit(
                "reorder_buffer_released",
                item,
                language=language,
                duration_ms=(time.perf_counter() - item.languages[language].ready_at) * 1000,
            )
            targets = [p for p in item.playbacks.values() if p.language == language]
            if result is not None:
                for playback in targets:
                    self.device_buffers[playback.device_id].complete(sequence, result)
                if not targets:
                    result.status, result.error_message = Status.FAILED, "No assigned output device"
            else:
                for playback in targets:
                    playback.status = item.languages[language].status
                    playback.error_message = item.languages[language].error_message
                    self.device_buffers[playback.device_id].complete(sequence, None)
            self.dispatched.add((sequence, language))
            self._finalize(item)

    async def _device_dispatch(self, device: str) -> None:
        while True:
            sequence, result = await self.device_buffers[device].next()
            item = self.instructions[sequence]
            if result is not None:
                await self._enqueue(item, result, item.playbacks[device])
            self._finalize(item)

    async def _enqueue(
        self, item: Instruction, result: LanguageResult, playback: PlaybackResult
    ) -> None:
        try:
            self._guard(item)
            priority = item.priority if self.settings.queue.priority_enabled else 2
            playback.queued_at = time.perf_counter()
            async with asyncio.timeout(
                min(self.settings.timeout.playback_seconds, item.deadline - time.perf_counter())
            ):
                await self.output_queues[playback.device_id].put(
                    (priority, item.sequence_id, result)
                )
                self.playback_wake[playback.device_id].set()
            device = playback.device_id
            self.queue_high_water[device] = max(
                self.queue_high_water[device], self.output_queues[device].qsize()
            )
            self.log.emit("playback_queued", item, language=result.language, device_id=device)
        except asyncio.CancelledError:
            playback.status = Status.CANCELLED
            if asyncio.current_task().cancelling():
                raise
        except Exception as exc:
            playback.status = Status.EXPIRED if item.expired else Status.FAILED
            playback.error_message = type(exc).__name__

    async def _playback(self, device: str) -> None:
        queue = self.output_queues[device]
        while True:
            # One owner of the physical stream. Alarm bypasses normal FIFO without
            # opening a competing stream; cancelled normal records are still accounted for.
            if not self.alarm_queues[device].empty():
                alert = self.alarm_queues[device].get_nowait()
                try:
                    await self._play_alarm(device, alert)
                finally:
                    self.alarm_queues[device].task_done()
                continue
            if queue.empty():
                self.playback_wake[device].clear()
                await self.playback_wake[device].wait()
                continue
            _, sequence, result = queue.get_nowait()
            item = self.instructions[sequence]
            playback = item.playbacks[device]
            try:
                self._guard(item)
                playback.status = Status.PLAYING
                self._refresh_stage(item)
                playback.started_at = time.perf_counter()
                self.log.emit(
                    "playback_started",
                    item,
                    language=result.language,
                    device_id=device,
                    duration_ms=(playback.started_at - playback.queued_at) * 1000,
                    end_to_start_ms=(
                        playback.started_at - (item.recording_ended_at or item.accepted_at)
                    )
                    * 1000,
                )
                async with asyncio.timeout(
                    min(self.settings.timeout.playback_seconds, item.deadline - time.perf_counter())
                ):
                    async with self.output_locks[device]:
                        self._guard(item)
                        task = asyncio.create_task(self.outputs[device].play(result.audio_path))
                        self.playing_tasks[device] = task
                        await task
                self._guard(item)
                playback.status = Status.COMPLETED
            except asyncio.CancelledError:
                playback.status = Status.CANCELLED
                playback.error_message = "Playback cancelled"
                await self._safe_stop(device)
                if asyncio.current_task().cancelling():
                    raise
            except Exception as exc:
                playback.status = Status.EXPIRED if item.expired else Status.FAILED
                playback.error_message = type(exc).__name__
                await self._safe_stop(device)
                self.log.emit(
                    "device_playback_failed", item, device_id=device, error_code=type(exc).__name__
                )
            finally:
                self.playing_tasks.pop(device, None)
                playback.ended_at = time.perf_counter()
                self.log.emit(
                    "playback_completed",
                    item,
                    language=result.language,
                    device_id=device,
                    status=str(playback.status),
                    duration_ms=(playback.ended_at - (playback.started_at or playback.queued_at))
                    * 1000,
                )
                queue.task_done()
                self._finalize(item)

    async def _play_alarm(self, device: str, alert: EmergencyAlert) -> None:
        playback = alert.playbacks[device]
        try:
            # Queue/open/lock wait also counts against the ten-second alarm TTL.
            remaining = 10 - (time.perf_counter() - alert.accepted_at)
            if remaining <= 0:
                raise TimeoutError("Emergency alert expired before playback")
            async with asyncio.timeout(min(self.settings.timeout.playback_seconds, remaining)):
                async with self.output_locks[device]:
                    playback.status = Status.PLAYING
                    playback.started_at = time.perf_counter()
                    self.log.emit(
                        "emergency_playback_started", device_id=device, alert_id=alert.alert_id
                    )
                    await self.outputs[device].play(self.alarm_path)
            playback.status = Status.COMPLETED
        except asyncio.CancelledError:
            playback.status = Status.CANCELLED
            playback.error_message = "Emergency cancelled during shutdown"
            await self._safe_stop(device)
            raise
        except Exception as exc:
            playback.status = Status.EXPIRED if isinstance(exc, TimeoutError) else Status.FAILED
            playback.error_message = type(exc).__name__
            await self._safe_stop(device)
        finally:
            playback.ended_at = time.perf_counter()
            self.log.emit(
                "emergency_playback_completed",
                device_id=device,
                alert_id=alert.alert_id,
                status=str(playback.status),
                error_code=playback.error_message,
            )

    def _refresh_stage(self, item: Instruction) -> None:
        if item.status in TERMINAL:
            return
        if any(p.status == Status.PLAYING for p in item.playbacks.values()):
            item.transition(Status.PLAYING)
            return
        states = {r.status for r in item.languages.values()}
        for stage in (Status.TRANSLATING, Status.SYNTHESIZING, Status.WAITING_FOR_PLAYBACK):
            if stage in states:
                item.transition(stage)
                return

    async def _safe_stop(self, device: str) -> None:
        try:
            await asyncio.wait_for(self.outputs[device].stop(), 3)
        except Exception as exc:
            self.log.emit("device_stop_failed", device_id=device, error_code=type(exc).__name__)

    def _finalize(self, item: Instruction) -> None:
        self._refresh_stage(item)
        if item.status in TERMINAL or any(
            (item.sequence_id, lang) not in self.dispatched for lang in item.target_languages
        ):
            return
        if any(p.status not in TERMINAL for p in item.playbacks.values()):
            return
        for lang, result in item.languages.items():
            if result.status not in TERMINAL:
                states = [p.status for p in item.playbacks.values() if p.language == lang]
                result.status = (
                    Status.COMPLETED
                    if states and all(s == Status.COMPLETED for s in states)
                    else Status.PARTIALLY_FAILED
                    if Status.COMPLETED in states
                    else Status.FAILED
                )
        states = [p.status for p in item.playbacks.values()] + [
            r.status for r in item.languages.values()
        ]
        if item.sequence_id in self.cancelled:
            status = Status.CANCELLED
        elif all(s == Status.COMPLETED for s in states):
            status = Status.COMPLETED
        elif Status.COMPLETED in states or Status.PARTIALLY_FAILED in states:
            status = Status.PARTIALLY_FAILED
        else:
            status = Status.EXPIRED if item.expired else Status.FAILED
        item.transition(status)
        item.completed_at = time.perf_counter()
        self.log.emit(
            "instruction_completed"
            if status == Status.COMPLETED
            else "instruction_expired"
            if status == Status.EXPIRED
            else "instruction_failed",
            item,
            duration_ms=(item.completed_at - item.accepted_at) * 1000,
        )
        self.done[item.sequence_id].set()

    async def wait_idle(self, timeout: float = 120) -> None:
        async with asyncio.timeout(timeout):
            await self.input.join()
            await asyncio.gather(*(event.wait() for event in list(self.done.values())))
            await asyncio.gather(*(queue.join() for queue in self.output_queues.values()))
            await asyncio.gather(*(queue.join() for queue in self.alarm_queues.values()))
            await asyncio.to_thread(self.log.flush)

    async def cancel_instruction(self, sequence: int) -> None:
        item = self.instructions[sequence]
        if item.status in TERMINAL:
            return
        self.cancelled.add(sequence)
        if sequence in self.processing:
            self.processing[sequence].cancel()
        for device, playback in item.playbacks.items():
            if playback.status == Status.PLAYING:
                await self.outputs[device].stop()

    async def close(self, drain: bool = True, timeout: float = 30) -> None:
        if self.closed:
            return
        self.accepting = False
        if drain:
            try:
                await self.wait_idle(timeout)
            except (TimeoutError, FieldVoiceError) as exc:
                self.log.emit("shutdown_drain_timeout", error_code=type(exc).__name__)
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        for alert in self.emergencies:
            for playback in alert.playbacks.values():
                if playback.status not in TERMINAL:
                    playback.status = Status.CANCELLED
                    playback.error_message = "Emergency cancelled during shutdown"
                    self.log.emit(
                        "emergency_playback_completed",
                        device_id=playback.device_id,
                        alert_id=alert.alert_id,
                        status=str(playback.status),
                        error_code=playback.error_message,
                    )
        for sequence, item in self.instructions.items():
            if item.status not in TERMINAL:
                for p in item.playbacks.values():
                    if p.status not in TERMINAL:
                        p.status = Status.CANCELLED
                for r in item.languages.values():
                    if r.status not in TERMINAL:
                        r.status = Status.CANCELLED
                item.transition(Status.CANCELLED)
                item.completed_at = time.perf_counter()
                self.done[sequence].set()
                self.log.emit("instruction_cancelled", item)
        for device, output in self.outputs.items():
            try:
                await asyncio.wait_for(output.close(), 5)
            except Exception as exc:
                self.log.emit(
                    "device_close_failed", device_id=device, error_code=type(exc).__name__
                )
        try:
            await asyncio.to_thread(self._finish_session_files)
        finally:
            self.log.emit("session_closed")
            try:
                await asyncio.to_thread(self.log.close)
            finally:
                self.closed = True

    def _finish_session_files(self) -> None:
        # Run disk cleanup/serialization outside the GUI/event-loop thread.
        # Normalize copies may contain real speech. Do not retain by default.
        if not self.settings.app.retain_content:
            for path in (self.session / "inputs").glob("*.wav"):
                path.unlink(missing_ok=True)
            if self.settings.app.mode != "full_mock":
                # Only delete audio created by this session; user's source WAV is untouched.
                for folder in [
                    self.session / "cache",
                    *(self.session / device for device in self.outputs),
                ]:
                    for path in folder.glob("*.wav"):
                        path.unlink(missing_ok=True)
        else:
            content = [
                {
                    "sequence_id": i.sequence_id,
                    "status": str(i.status),
                    "raw_text": i.raw_text,
                    "corrected_text": i.corrected_text,
                    "changes": i.changes,
                    "translations": {lang: r.translated_text for lang, r in i.languages.items()},
                }
                for i in self.instructions.values()
            ]
            (self.session / "results.json").write_text(
                json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8"
            )
