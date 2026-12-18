import os
from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication


def configure_fonts(app: QApplication) -> None:
    # Also register fonts for Qt offscreen, where the system font database may be empty.
    font_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name in ("segoeui.ttf", "malgun.ttf", "malgunbd.ttf", "LeelawUI.ttf", "Nirmala.ttc"):
        path = font_dir / name
        if path.is_file():
            QFontDatabase.addApplicationFont(str(path))
    font = QFont()
    font.setFamilies(["Malgun Gothic", "Segoe UI", "Leelawadee UI", "Nirmala UI", "sans-serif"])
    font.setPointSize(10)
    app.setFont(font)
