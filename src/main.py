"""iOS Flash Tool 入口。"""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt5.QtWidgets import QApplication

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src.ui.main_window import MainWindow  # type: ignore[no-redef]
    from src.utils import i18n  # type: ignore[no-redef]
else:
    from .ui.main_window import MainWindow
    from .utils import i18n


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(i18n.tr("iOS Flash Tool（iOS 刷机工具）"))
    app.setOrganizationName("OpenSource")
    window = MainWindow()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
