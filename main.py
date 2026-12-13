"""MotoScan Desktop entry point."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from motoscan.ui.main_window import MainWindow


def database_path() -> Path:
    """Keep source-mode data in the project and packaged data in user AppData."""
    if getattr(sys, "frozen", False):
        local_app_data = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return local_app_data / "MotoScan" / "motoscan.db"
    return Path(__file__).resolve().parent / "data" / "motoscan.db"


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("MotoScan Desktop")
    app.setOrganizationName("MotoScan")
    app.setStyle("Fusion")
    window = MainWindow(database_path=database_path())
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
