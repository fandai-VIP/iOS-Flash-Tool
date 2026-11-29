"""可复用界面控件：设备卡片、日志面板、日志信号桥与后台任务线程。"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable, Optional

from PyQt5.QtCore import Qt, QObject, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QFileDialog, QGroupBox, QHBoxLayout, QLabel, QPlainTextEdit,
    QPushButton, QVBoxLayout, QWidget,
)

from ..core.device import DeviceInfo, mode_text
from ..utils.i18n import tr
from ..utils.logger import export_diagnostics


class TaskWorker(QThread):
    """在后台执行耗时函数，避免阻塞 Qt 事件循环。"""

    finished_ok = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, function: Callable, *args, **kwargs) -> None:
        super().__init__()
        self._function = function
        self._args = args
        self._kwargs = kwargs

    def run(self) -> None:
        try:
            result = self._function(*self._args, **self._kwargs)
        except Exception as exc:  # 线程内统一捕获，交给主线程展示
            self.failed.emit(f"{type(exc).__name__}: {exc}")
        else:
            self.finished_ok.emit(result)


class QtLogHandler(logging.Handler, QObject):
    """把 Python 日志转发到 Qt 信号。"""

    message = pyqtSignal(str)

    def __init__(self) -> None:
        logging.Handler.__init__(self)
        QObject.__init__(self)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.message.emit(self.format(record))
        except Exception:
            pass


class DeviceCard(QGroupBox):
    """设备状态卡片。"""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(tr("设备状态"), parent)
        self.view = QLabel(tr("未连接"))
        self.view.setWordWrap(True)
        self.view.setTextInteractionFlags(
            Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard
        )
        layout = QVBoxLayout(self)
        layout.addWidget(self.view)

    def set_device(self, info: DeviceInfo) -> None:
        self.setTitle(tr("设备状态"))
        self.view.setText(info.summary() if info.mode else tr("未连接"))

    def refresh_text(self) -> None:
        """语言切换后由外部重新传入信息；这里只重置标题。"""
        self.setTitle(tr("设备状态"))


class LogPane(QWidget):
    """日志显示与诊断包导出。"""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.view = QPlainTextEdit(self)
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(3000)
        self.view.setPlaceholderText(tr("运行日志会显示在这里。"))
        self.export_button = QPushButton(tr("导出诊断包"))
        self.export_button.clicked.connect(self.export)

        layout = QVBoxLayout(self)
        layout.addWidget(self.view)
        controls = QHBoxLayout()
        controls.addStretch(1)
        controls.addWidget(self.export_button)
        layout.addLayout(controls)

    def append(self, text: str) -> None:
        self.view.appendPlainText(text)

    def export(self) -> None:
        target, selected = QFileDialog.getSaveFileName(
            self, tr("导出诊断包"), "ift_diagnostics.zip", "ZIP (*.zip)"
        )
        if not target:
            return
        export_diagnostics(Path(target))
        self.append(f"{tr('完成')}: {target}")

    def refresh_text(self) -> None:
        self.view.setPlaceholderText(tr("运行日志会显示在这里。"))
        self.export_button.setText(tr("导出诊断包"))


def display_mode(mode: str) -> str:
    return mode_text(mode)
