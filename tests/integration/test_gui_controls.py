import asyncio
import threading
from pathlib import Path
from types import SimpleNamespace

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
        closing=False, jobs=set(), error=SimpleNamespace(setText=messages.append)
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
