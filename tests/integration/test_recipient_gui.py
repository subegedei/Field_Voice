from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from fieldvoice.core.models import Status
from fieldvoice.core.settings import Settings
from fieldvoice.gui.main_window import MainWindow

_app = None


@pytest.fixture
def gui_window(settings, tmp_path, monkeypatch):
    global _app
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    _app = QApplication.instance() or QApplication([])
    settings.app.output_root = tmp_path
    window = MainWindow(settings)
    window.timer.stop()
    yield window
    window.deleteLater()
    _app.processEvents()


async def test_gui_registration_checkboxes_and_all_alarm(gui_window, tmp_path):
    w = gui_window
    await w.pipeline.start()
    try:
        with pytest.raises(ValueError, match="수신자"):
            w.checked_recipients()
        w.recipient_name.setText("응우옌")
        w.language_choice.setCurrentText("vi")
        await w.change_language()
        w.recipient_name.setText("라메시")
        w.language_choice.setCurrentText("ne")
        await w.register_recipient()
        w.recipients.item(0, 0).setCheckState(Qt.CheckState.Checked)
        await w.submit_text()
        await w.pipeline.wait_idle(5)
        first = w.pipeline.instructions[1]
        assert set(first.playbacks) == {"VIRTUAL_SPEAKER_01"}
        assert first.target_languages == ["vi"] and first.status == Status.COMPLETED
        w.select_all.click()
        assert len(w.checked_recipients()) == 4
        w.check_all_recipients(False)
        await w.send_alarm()
        await w.pipeline.wait_idle(5)
        w.render()
        assert len(w.pipeline.emergencies[-1].playbacks) == 4
        assert "COMPLETED" in w.alarm_status.text()
        path = tmp_path / "registered.yaml"
        await w.write_settings(path, w.settings.model_dump(mode="json"))
        import yaml

        restored = Settings.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        assert restored.devices[0].display_name == "응우옌"
        assert restored.devices[-1].display_name == "라메시"
    finally:
        await w.pipeline.close(drain=False)


async def test_recording_snapshots_recipients_and_alarm_discards_old_recording(gui_window):
    w = gui_window
    captures = []

    async def start(device):
        w.recorder.stream = object()

    async def stop(path=None):
        w.recorder.stream = None
        return path

    async def submit(**kwargs):
        captures.append(kwargs)

    w.recorder = SimpleNamespace(stream=None, start=start, stop=stop)
    w.pipeline.submit = submit
    w.recipients.item(0, 0).setCheckState(Qt.CheckState.Checked)
    await w.start_recording()
    w.check_all_recipients(True)
    await w.stop_recording(True)
    assert captures[0]["device_ids"] == ["VIRTUAL_SPEAKER_01"]
    assert isinstance(captures[0]["audio_path"], Path)
    await w.start_recording()
    w.pipeline.alarm_generation += 1
    await w.stop_recording(True)
    assert len(captures) == 1
    await w.pipeline.close(drain=False)
