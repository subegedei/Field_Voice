"""Render and exercise our own Qt UI offscreen, with mock providers only."""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402
from qasync import QEventLoop  # noqa: E402

from fieldvoice.core.models import Status  # noqa: E402
from fieldvoice.core.settings import load_settings  # noqa: E402
from fieldvoice.gui.fonts import configure_fonts  # noqa: E402
from fieldvoice.gui.main_window import MainWindow  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("outputs/gui-preview.png"))
    args = parser.parse_args()
    app = QApplication([])
    configure_fonts(app)
    app.setQuitOnLastWindowClosed(False)
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)
    settings = load_settings(mode="full_mock")
    settings.simulation.playback_mode = "instant"
    for device, name in zip(settings.devices, ["응우옌", "솜차이", "라메시"], strict=True):
        device.display_name = name
    window = MainWindow(settings)
    window.show()

    async def exercise() -> None:
        await window.start()
        window.check_all_recipients(True)
        window.text.setPlainText("안전모를 착용해 주세요.")
        await window.submit_text()
        await window.pipeline.wait_idle(10)
        window.pipeline.translator.fail_languages = {"th"}
        await window.pipeline.submit(text="지개차 주변에 접근하지 마세요.")
        await window.pipeline.wait_idle(10)
        assert window.pipeline.instructions[1].status == Status.COMPLETED
        assert window.pipeline.instructions[2].status == Status.PARTIALLY_FAILED
        window.render()
        window.instructions.selectRow(0)
        window.show_selected()
        app.processEvents()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        assert window.grab().save(str(args.output))
        window.tabs.setCurrentIndex(1)
        app.processEvents()
        assert window.grab().save(str(args.output.with_stem(args.output.stem + "-devices")))
        print(f"GUI smoke passed: {args.output.resolve()}")

    with loop:
        try:
            loop.run_until_complete(exercise())
        finally:

            async def close_window() -> None:
                loop.call_soon(window.close)
                await asyncio.wait_for(window.closed_event.wait(), 10)

            loop.run_until_complete(close_window())
        assert window.pipeline.closed
        assert not window.jobs


if __name__ == "__main__":
    main()
