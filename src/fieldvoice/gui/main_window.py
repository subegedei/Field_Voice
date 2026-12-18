from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

import yaml
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from qasync import QEventLoop, asyncClose

from fieldvoice.audio.audio_converter import write_tone
from fieldvoice.audio.device_manager import AudioDevice, list_devices
from fieldvoice.audio.real_output import RealAudioOutput
from fieldvoice.audio.recorder import Recorder
from fieldvoice.bootstrap import build_pipeline
from fieldvoice.core.models import TERMINAL, Status
from fieldvoice.core.settings import ROOT, Settings
from fieldvoice.gui.fonts import configure_fonts


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings
        self.pipeline = build_pipeline(settings)
        self.recorder = Recorder(settings.audio)
        self.jobs: set[asyncio.Task] = set()
        self.hardware: list[AudioDevice] = []
        self.preview: RealAudioOutput | None = None
        self.closing = False
        self.shutdown_errors: list[str] = []
        self.closed_event = asyncio.Event()
        self.ptt_lock = asyncio.Lock()
        self.setWindowTitle("FieldVoice · 다국어 업무 지시")
        self.resize(1220, 850)
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        title = QLabel("FieldVoice  /  현장 업무 지시")
        title.setStyleSheet("font-size: 25px; font-weight: 700; color: #8ee6d5;")
        layout.addWidget(title)
        self.banner = QLabel(
            "FULL MOCK · 예제 번역 / 테스트 톤 / 가상 스피커"
            if settings.app.mode == "full_mock"
            else f"{settings.app.mode.upper()} · 실제 AI Provider / 번역 정확도 별도 검증 필요"
        )
        self.banner.setStyleSheet("padding: 10px; background: #253b4c; color: #ffda8b;")
        layout.addWidget(self.banner)
        self.status = QLabel("시작 준비 중…")
        layout.addWidget(self.status)
        self.error = QLabel("")
        self.error.setWordWrap(True)
        self.error.setStyleSheet("color: #ff9e9e;")
        layout.addWidget(self.error)
        row = QHBoxLayout()
        self.manager = QLineEdit("manager_01")
        self.manager.setMaximumWidth(140)
        row.addWidget(QLabel("관리자"))
        row.addWidget(self.manager)
        self.priority = QComboBox()
        self.priority.addItems(["일반", "중요", "높음"])
        self.priority.setEnabled(settings.queue.priority_enabled)
        row.addWidget(self.priority)
        self.mic = QComboBox()
        self.mic.addItem("기본 마이크", None)
        row.addWidget(self.mic, 1)
        self.ptt = QPushButton("누르고 말하기 (PTT)")
        self.ptt.pressed.connect(lambda: self.launch(self.start_recording()))
        self.ptt.released.connect(lambda: self.launch(self.stop_recording(True)))
        self.ptt.setEnabled(settings.app.mode != "full_mock")
        row.addWidget(self.ptt)
        cancel = QPushButton("녹음 취소")
        cancel.clicked.connect(lambda: self.launch(self.stop_recording(False)))
        row.addWidget(cancel)
        self.level = QProgressBar()
        self.level.setMaximumWidth(100)
        row.addWidget(self.level)
        layout.addLayout(row)
        self.text = QPlainTextEdit("안전모를 착용해 주세요.")
        self.text.setMaximumHeight(90)
        self.text.setPlaceholderText("한국어 업무 지시를 입력하세요")
        layout.addWidget(self.text)
        actions = QHBoxLayout()
        submit = QPushButton("업무 지시 보내기")
        submit.setStyleSheet("background: #227c71; font-weight: 700; padding: 10px;")
        submit.clicked.connect(lambda: self.launch(self.submit_text()))
        actions.addWidget(submit)
        file_button = QPushButton("WAV 불러오기")
        file_button.clicked.connect(self.choose_wav)
        actions.addWidget(file_button)
        demo = QPushButton("예제 7개 시연")
        demo.clicked.connect(lambda: self.launch(self.demo()))
        actions.addWidget(demo)
        cancel_instruction = QPushButton("선택한 지시 취소")
        cancel_instruction.clicked.connect(lambda: self.launch(self.cancel_selected()))
        actions.addWidget(cancel_instruction)
        layout.addLayout(actions)
        splitter = QSplitter(Qt.Orientation.Vertical)
        self.instructions = QTableWidget(0, 4)
        self.instructions.setHorizontalHeaderLabels(["접수 번호", "관리자", "상태", "한국어 지시"])
        self.instructions.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.instructions.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.instructions.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        for column in (0, 1, 2):
            self.instructions.horizontalHeader().setSectionResizeMode(
                column, QHeaderView.ResizeMode.ResizeToContents
            )
        self.instructions.itemSelectionChanged.connect(self.show_selected)
        splitter.addWidget(self.instructions)
        self.tabs = QTabWidget()
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.tabs.addTab(self.details, "원문 · 보정 · 번역 결과")
        device_page = QWidget()
        device_layout = QVBoxLayout(device_page)
        self.devices = QTableWidget(0, 6)
        self.devices.setHorizontalHeaderLabels(
            ["장치", "언어", "연결", "현재 지시", "대기", "마지막 오류"]
        )
        self.devices.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.devices.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        device_layout.addWidget(self.devices)
        controls = QHBoxLayout()
        self.device_choice = QComboBox()
        for d in settings.devices:
            self.device_choice.addItem(d.device_id)
        controls.addWidget(self.device_choice)
        self.language_choice = QComboBox()
        self.language_choice.addItems(settings.languages.targets)
        controls.addWidget(self.language_choice)
        self.button(controls, "언어 변경", self.change_language)
        self.button(controls, "테스트 톤", self.test_tone)
        self.button(controls, "재생 중지", self.stop_device)
        self.button(controls, "재연결", self.reconnect)
        self.button(controls, "장치 새로고침", self.refresh_hardware)
        device_layout.addLayout(controls)
        mapping = QHBoxLayout()
        self.physical_choice = QComboBox()
        mapping.addWidget(self.physical_choice, 1)
        self.button(mapping, "실제 장치 매핑", self.map_physical)
        save = QPushButton("설정 저장")
        save.clicked.connect(self.save_settings)
        mapping.addWidget(save)
        device_layout.addLayout(mapping)
        self.tabs.addTab(device_page, "장치 관리")
        self.monitor = QPlainTextEdit()
        self.monitor.setReadOnly(True)
        self.tabs.addTab(self.monitor, "실시간 대기열")
        splitter.addWidget(self.tabs)
        layout.addWidget(splitter, 1)
        preview_row = QHBoxLayout()
        self.preview_language = QComboBox()
        self.preview_language.addItems(settings.languages.targets)
        preview_row.addWidget(self.preview_language)
        self.button(preview_row, "선택 지시 음성 미리 듣기", self.preview_selected)
        layout.addLayout(preview_row)
        layout.addWidget(
            QLabel(
                "기계 번역의 정확성은 별도 검토가 필요합니다. 안전 경보 체계를 대체하지 않습니다."
            )
        )
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #14212e; color: #e4edf5; font-size: 13px; }
            QPlainTextEdit, QLineEdit, QTableWidget, QComboBox { background: #1c2d3d;
                border: 1px solid #385064; padding: 5px; selection-background-color: #326974; }
            QPushButton { background: #2c4357; border-radius: 4px; padding: 7px; }
            QPushButton:hover { background: #395a70; }
            QPushButton:disabled { color: #73818e; }
            QHeaderView::section { background: #263e51; padding: 6px; border: none; }
        """)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.render)
        self.timer.start(150)

    def button(self, layout: QHBoxLayout, text: str, action) -> None:
        button = QPushButton(text)
        button.clicked.connect(lambda: self.launch(action()))
        layout.addWidget(button)

    def launch(self, coroutine) -> None:
        if self.closing or len(self.jobs) >= 32:
            coroutine.close()
            self.error.setText("종료 중이거나 대기 작업이 많습니다. 잠시 후 다시 시도하세요.")
            return
        task = asyncio.create_task(coroutine)
        self.jobs.add(task)

        def finished(done: asyncio.Task) -> None:
            self.jobs.discard(done)
            if not done.cancelled() and done.exception():
                self.error.setText(str(done.exception()))

        task.add_done_callback(finished)

    async def start(self) -> None:
        await self.pipeline.start()
        await self.refresh_hardware()

    async def submit_text(self) -> None:
        self.error.clear()
        await self.pipeline.submit(
            text=self.text.toPlainText(),
            manager_id=self.manager.text().strip() or "manager_01",
            priority=[2, 1, 0][self.priority.currentIndex()],
        )
        self.render()

    def choose_wav(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "WAV 선택", "", "WAV (*.wav)")
        if path:
            self.launch(self.pipeline.submit(audio_path=Path(path), manager_id=self.manager.text()))

    async def demo(self) -> None:
        data = await asyncio.to_thread(
            (ROOT / "fixtures/instructions.json").read_text, encoding="utf-8"
        )
        texts = json.loads(data)
        for text in texts:
            await self.pipeline.submit(text=text, manager_id=self.manager.text())

    async def start_recording(self) -> None:
        async with self.ptt_lock:
            await self.recorder.start(self.mic.currentData())

    async def stop_recording(self, submit: bool) -> None:
        async with self.ptt_lock:
            if self.recorder.stream is None:
                return
            path = self.pipeline.session / "inputs" / f"recording_{time.time_ns()}.wav"
            ended = time.perf_counter()
            wav = await self.recorder.stop(path if submit else None)
            if wav:
                await self.pipeline.submit(
                    audio_path=wav, manager_id=self.manager.text(), recording_ended_at=ended
                )

    def selected(self):
        row = self.instructions.currentRow()
        if row < 0 or self.instructions.item(row, 0) is None:
            return None
        return self.pipeline.instructions.get(int(self.instructions.item(row, 0).text()))

    async def cancel_selected(self) -> None:
        if item := self.selected():
            await self.pipeline.cancel_instruction(item.sequence_id)

    def show_selected(self) -> None:
        item = self.selected()
        if not item:
            return
        lines = [
            f"#{item.sequence_id}  {item.status}",
            f"원문: {item.raw_text or ''}",
            f"보정: {item.corrected_text or ''}",
            f"변경 기록: {json.dumps(item.changes, ensure_ascii=False)}",
            "",
        ]
        for lang, result in item.languages.items():
            lines += [
                f"{lang} · {result.status}",
                result.translated_text or "",
            ]
            if result.error_message:
                lines.append(result.error_message)
            lines.append("")
        self.details.setPlainText("\n".join(lines))

    def idle_required(self) -> None:
        if any(i.status not in TERMINAL for i in self.pipeline.instructions.values()):
            raise ValueError("처리 중인 지시가 끝난 뒤 장치 설정을 변경하세요.")

    async def change_language(self) -> None:
        self.idle_required()
        device = self.device_choice.currentText()
        for d in self.settings.devices:
            if d.device_id == device:
                d.language = self.language_choice.currentText()

    async def refresh_hardware(self) -> None:
        self.hardware = await asyncio.to_thread(list_devices)
        self.mic.clear()
        self.mic.addItem("기본 마이크", None)
        self.physical_choice.clear()
        for d in self.hardware:
            if d.input_channels:
                self.mic.addItem(f"{d.name} / {d.host_api}", d.index)
            if d.output_channels:
                self.physical_choice.addItem(f"{d.name} / {d.host_api}", d)

    async def map_physical(self) -> None:
        self.idle_required()
        if self.settings.app.mode != "hardware_demo":
            raise ValueError("실제 출력 매핑은 hardware_demo에서 사용하세요.")
        physical = self.physical_choice.currentData()
        if not physical:
            raise ValueError("출력 장치를 먼저 검색하세요.")
        device = self.device_choice.currentText()
        data = self.settings.model_dump(mode="json")
        for d in data["devices"]:
            if d["device_id"] == device:
                d.update(device_name=physical.name, host_api=physical.host_api, output_type="real")
        validated = Settings.model_validate(data)
        previous = self.pipeline.outputs[device]
        output = RealAudioOutput(physical.name, physical.host_api)
        try:
            await output.open()
            await previous.close()
        except Exception:
            await output.close()
            raise
        self.pipeline.outputs[device] = output
        self.settings.devices = validated.devices

    async def reconnect(self) -> None:
        self.idle_required()
        device = self.device_choice.currentText()
        output = self.pipeline.outputs[device]
        if hasattr(output, "connected"):
            output.connected = True
        await output.close()
        await output.open()
        self.pipeline.log.emit("device_reconnected", device_id=device)

    async def stop_device(self) -> None:
        await self.pipeline.outputs[self.device_choice.currentText()].stop()

    async def test_tone(self) -> None:
        self.idle_required()
        device = self.device_choice.currentText()
        path = self.pipeline.session / "test_tone.wav"
        await asyncio.to_thread(write_tone, path, 440, 0.3)
        async with self.pipeline.output_locks[device]:
            await self.pipeline.outputs[device].play(path)

    async def preview_selected(self) -> None:
        item = self.selected()
        if item is None:
            raise ValueError("지시를 먼저 선택하세요.")
        result = item.languages[self.preview_language.currentText()]
        if not result.audio_path:
            raise ValueError("아직 음성이 생성되지 않았습니다.")
        self.idle_required()
        if self.preview is not None:
            raise ValueError("미리 듣기가 진행 중입니다.")
        import sounddevice as sd

        default_index = int(sd.default.device[1])
        devices = await asyncio.to_thread(list_devices)
        default = next(d for d in devices if d.index == default_index)
        mapped = next(
            (
                d.device_id
                for d in self.settings.devices
                if d.device_name == default.name and d.host_api == default.host_api
            ),
            None,
        )
        self.preview = (
            self.pipeline.outputs[mapped]
            if mapped
            else RealAudioOutput(default.name, default.host_api)
        )
        try:
            if mapped:
                async with self.pipeline.output_locks[mapped]:
                    await self.preview.play(result.audio_path)
            else:
                await self.preview.open()
                await self.preview.play(result.audio_path)
        finally:
            if not mapped:
                await self.preview.close()
            self.preview = None

    def save_settings(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "설정 저장", "fieldvoice-settings.yaml", "YAML (*.yaml)"
        )
        if path:
            self.launch(self.write_settings(Path(path), self.settings.model_dump(mode="json")))

    async def write_settings(self, path: Path, snapshot: dict) -> None:
        def write() -> None:
            path.write_text(yaml.safe_dump(snapshot, allow_unicode=True), encoding="utf-8")

        await asyncio.to_thread(write)

    def render(self) -> None:
        if self.pipeline.log.error:
            self.error.setText(f"이벤트 기록 실패: {self.pipeline.log.error}")
        items = list(self.pipeline.instructions.values())
        provider_label = "Mock" if self.settings.app.mode == "full_mock" else "OpenAI / Edge TTS"
        self.status.setText(
            f"STT: {'Mock' if self.settings.app.mode == 'full_mock' else self.settings.stt.model}"
            f"  |  번역/TTS: {provider_label}"
            f"  |  처리 중 {sum(i.status not in TERMINAL for i in items)}"
            f"  |  입력 대기 {self.pipeline.input.qsize()}"
            f"  |  출력 대기 {sum(q.qsize() for q in self.pipeline.output_queues.values())}"
            f"  |  소음 저감 {'켜짐' if self.settings.audio.noise_reduction.enabled else '꺼짐'}"
        )
        selected = self.selected()
        self.instructions.blockSignals(True)
        visible = items[-200:]
        self.instructions.setRowCount(len(visible))
        for row, item in enumerate(visible):
            for col, value in enumerate(
                [
                    item.sequence_id,
                    item.manager_id,
                    item.status,
                    item.corrected_text or item.raw_text or "음성 인식 중",
                ]
            ):
                self.instructions.setItem(row, col, QTableWidgetItem(str(value)))
                self.instructions.item(row, col).setToolTip(str(value))
            color = (
                "#8ee6b0"
                if item.status == Status.COMPLETED
                else ("#ffab91" if item.status in TERMINAL else "#ffd782")
            )
            self.instructions.item(row, 2).setForeground(QColor(color))
            if selected and selected.sequence_id == item.sequence_id:
                self.instructions.selectRow(row)
        self.instructions.blockSignals(False)
        self.devices.setRowCount(len(self.settings.devices))
        for row, d in enumerate(self.settings.devices):
            playing = [
                i
                for i in items
                if d.device_id in i.playbacks and i.playbacks[d.device_id].status == Status.PLAYING
            ]
            errors = [
                i.playbacks[d.device_id].error_message
                for i in items
                if d.device_id in i.playbacks and i.playbacks[d.device_id].error_message
            ]
            output = self.pipeline.outputs[d.device_id]
            connected = getattr(output, "connected", None)
            state = (
                "가상 연결"
                if connected
                else "가상 해제"
                if connected is False
                else (
                    "스트림 열림"
                    if output.stream is not None and output.stream.active
                    else "연결 확인 필요"
                )
            )
            values = [
                d.device_name or d.device_id,
                d.language,
                state,
                playing[0].sequence_id if playing else "—",
                self.pipeline.output_queues[d.device_id].qsize(),
                errors[-1] if errors else "—",
            ]
            for col, value in enumerate(values):
                self.devices.setItem(row, col, QTableWidgetItem(str(value)))
        self.monitor.setPlainText(
            "Sequence | Language | Stage / Status\n"
            + "\n".join(
                f"{i.sequence_id:06d} | {lang} | {r.status}"
                for i in visible
                for lang, r in i.languages.items()
            )
        )
        self.show_selected()
        self.level.setValue(min(100, round(self.recorder.level * 400)))
        if self.recorder.full and self.recorder.stream is not None and not self.ptt_lock.locked():
            self.launch(self.stop_recording(True))

    @asyncClose
    async def closeEvent(self, event) -> None:
        self.closing = True
        self.timer.stop()
        for task in list(self.jobs):
            task.cancel()
        await asyncio.gather(*self.jobs, return_exceptions=True)
        cleanup = [self.recorder.stop]
        if self.preview:
            cleanup.append(self.preview.close)
        cleanup.append(lambda: self.pipeline.close(drain=False))
        closer = getattr(self.pipeline.translator, "close", None)
        if closer:
            cleanup.append(closer)
        for close in cleanup:
            try:
                await close()
            except Exception as exc:
                self.shutdown_errors.append(type(exc).__name__)
                self.error.setText(f"종료 정리 실패: {type(exc).__name__}")
                print(f"FieldVoice shutdown: {type(exc).__name__}", file=sys.stderr)
        event.accept()
        self.closed_event.set()


def run_gui(settings: Settings) -> None:
    app = QApplication.instance() or QApplication([])
    configure_fonts(app)
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)
    window = MainWindow(settings)
    window.show()
    with loop:
        loop.run_until_complete(window.start())
        loop.run_forever()
