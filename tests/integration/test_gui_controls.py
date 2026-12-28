import asyncio
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from fieldvoice.gui.main_window import MainWindow


async def test_settings_save_keeps_event_loop_responsive(monkeypatch, tmp_path):
    original = Path.write_text
    entered, release = threading.Event(), threading.Event()

    def slow_write(path, *args, **kwargs):
        entered.set()
        assert release.wait(2)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", slow_write)
    path = tmp_path / "settings.yaml"
    snapshot = {"app": {"name": "현장 설정"}}
    saving = asyncio.create_task(MainWindow.write_settings(None, path, snapshot))
    try:
        assert await asyncio.to_thread(entered.wait, 1)
        assert not saving.done()
        assert await asyncio.wait_for(asyncio.sleep(0.005, result=True), 0.2)
    finally:
        release.set()
        await saving
    assert yaml.safe_load(path.read_text(encoding="utf-8")) == snapshot


async def test_gui_work_is_bounded_and_new_work_rejected_while_closing():
    messages = []
    window = SimpleNamespace(
        calibration=None, closing=False, jobs=set(), error=SimpleNamespace(setText=messages.append)
    )
    gate = asyncio.Event()
    for _ in range(32):
        MainWindow.launch(window, gate.wait())
    excess = gate.wait()
    MainWindow.launch(window, excess)
    assert len(window.jobs) == 32 and excess.cr_frame is None and messages
    window.closing = True
    closing_work = gate.wait()
    MainWindow.launch(window, closing_work)
    assert closing_work.cr_frame is None
    gate.set()
    await asyncio.gather(*list(window.jobs))
    await asyncio.sleep(0)
    assert not window.jobs


@pytest.mark.parametrize("fail", [True, False])
async def test_swap_preserves_language_and_commits_after_save(tmp_path, monkeypatch, fail):
    from unittest.mock import AsyncMock, Mock

    from fieldvoice.core.settings import ROOT, load_settings

    monkeypatch.chdir(tmp_path)
    settings = load_settings(ROOT / "config/hardware_tuned_demo.yaml")
    outputs = {d.device_id: d.device_name for d in settings.devices}
    original = dict(outputs)
    identities = [(d.device_id, d.language) for d in settings.devices]
    window = SimpleNamespace(
        settings=settings,
        pipeline=SimpleNamespace(outputs=outputs),
        require_calibration_idle=Mock(),
        render=Mock(),
        check_status=Mock(),
        write_settings=AsyncMock(side_effect=OSError)
        if fail
        else MainWindow.write_settings.__get__(settings),
    )
    if fail:
        with pytest.raises(OSError):
            await MainWindow.swap_speakers(window)
        assert outputs == original
        assert [d.device_name for d in settings.devices] == list(original.values())
    else:
        await MainWindow.swap_speakers(window)
        saved = load_settings(Path("fieldvoice-settings.yaml"))
        assert [(d.device_id, d.language) for d in saved.devices] == identities
        a, b, c = original.values()
        assert list(outputs.values()) == [d.device_name for d in saved.devices] == [a, c, b]
    assert window.calibration is None


def test_calibration_pulses(tmp_path):
    import numpy as np
    import soundfile as sf

    from fieldvoice.audio.audio_converter import speaker_check_tone

    for n in (1, 2, 3):
        audio, rate = sf.read(speaker_check_tone(tmp_path / "pulse.wav", n))
        chunks = audio[rate:].reshape(n, rate // 2)
        assert np.all(np.max(abs(chunks[:, : rate // 4]), axis=1) > 0.05)
        assert not chunks[:, rate * 2 // 5 :].any()
