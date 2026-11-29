"""iOS 主屏风格组件：灵动岛任务实时显示、图标宫格、玻璃小组件、控制中心快捷开关。

只负责界面表现，不触碰任何刷机逻辑；点击通过信号交给主窗口处理。
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, Mapping

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

from ..utils.i18n import tr

ROOT = Path(__file__).resolve().parents[2]
WALLPAPER = ROOT / "assets" / "wallpaper.png"


def apply_ios_style(app: QApplication | None) -> None:
    """给整个应用套上 iOS 风格的全局样式表。"""
    if app is None:
        return
    # 壁纸由 BackdropWidget 按窗口尺寸自绘，样式表只保留兜底底色。
    app.setStyleSheet(f"""
        * {{
            font-family: "Microsoft YaHei", "Segoe UI", Arial, sans-serif;
            font-size: 13px;
        }}
        QWidget#iosCentral {{
            background-color: #0b1020;
            color: #ffffff;
        }}
        /* 灵动岛：任务实时显示 */
        QFrame#iosIsland {{
            background: #050608;
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 17px;
        }}
        QLabel#islandDot, QLabel#islandDotActive {{
            border-radius: 5px;
            max-width: 10px;
            min-width: 10px;
            max-height: 10px;
            min-height: 10px;
        }}
        QLabel#islandDot {{ background: #ff3b30; }}
        QLabel#islandDotActive {{ background: #30d158; }}
        QLabel#islandTitle {{
            color: #ffffff;
            font-size: 12px;
            font-weight: 600;
        }}
        QLabel#islandPercent {{
            color: #8ef0a8;
            font-size: 11px;
            font-weight: bold;
            min-width: 34px;
            qproperty-alignment: AlignRight;
        }}
        QLabel#iosStatusTime {{
            color: #ffffff;
            font-size: 15px;
            font-weight: 600;
        }}
        QLabel#iosStatusRight {{
            color: #ffffff;
            font-size: 12px;
        }}
        QFrame#iosWidget {{
            background: rgba(255, 255, 255, 0.12);
            border: 1px solid rgba(255, 255, 255, 0.28);
            border-radius: 20px;
        }}
        QLabel#iosClock {{
            color: #ffffff;
            font-size: 34px;
            font-weight: bold;
        }}
        QLabel#iosWidgetCaption {{
            color: #dce8ff;
            font-size: 12px;
        }}
        QLabel#iosWidgetStatus {{
            color: #ffffff;
            font-size: 14px;
            font-weight: 600;
            word-wrap: true;
        }}
        /* 顶部液态玻璃控件 */
        QLabel#glassLabel {{
            color: #ffffff;
            background: transparent;
        }}
        QComboBox#glassCombo, QPushButton#glassButton {{
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.38);
            border-radius: 14px;
            color: #ffffff;
            padding: 5px 12px;
            min-height: 18px;
            selection-background-color: rgba(255, 255, 255, 0.35);
        }}
        QComboBox#glassCombo:hover, QPushButton#glassButton:hover {{
            background: rgba(255, 255, 255, 0.26);
        }}
        QPushButton#glassButton:pressed {{ background: rgba(255, 255, 255, 0.36); }}
        QComboBox#glassCombo QListView {{
            background: rgba(24, 30, 44, 0.96);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.28);
            border-radius: 10px;
            padding: 4px;
        }}
        QComboBox#glassCombo::item {{ padding: 6px 10px; }}
        QPushButton {{
            background: #f2f2f7;
            color: #1c1c1e;
            border: 1px solid rgba(0, 0, 0, 0.06);
            border-radius: 10px;
            padding: 7px 12px;
        }}
        QPushButton:hover {{ background: #ffffff; }}
        QPushButton:pressed {{ background: #d9d9de; }}
        QPushButton#iosIcon {{
            background: rgba(255, 255, 255, 0.17);
            border: 1px solid rgba(255, 255, 255, 0.28);
            border-radius: 16px;
            color: #ffffff;
            font-size: 17px;
            padding-top: 3px;
        }}
        QPushButton#iosIcon:hover {{ background: rgba(255, 255, 255, 0.30); }}
        QPushButton#iosIcon:pressed {{ background: rgba(255, 255, 255, 0.40); }}
        QPushButton#iosToggle {{
            background: rgba(255, 255, 255, 0.15);
            border: 1px solid rgba(255, 255, 255, 0.24);
            border-radius: 28px;
            color: #ffffff;
            font-size: 16px;
        }}
        QPushButton#iosToggle:hover {{ background: rgba(255, 255, 255, 0.28); }}
        QComboBox, QLineEdit {{
            background: #ffffff;
            color: #1c1c1e;
            border: 1px solid #d1d1d6;
            border-radius: 8px;
            padding: 5px 8px;
            min-height: 18px;
        }}
        QGroupBox {{
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.26);
            border-radius: 14px;
            background: rgba(255, 255, 255, 0.08);
            margin-top: 12px;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 12px;
            padding: 0 5px;
            color: #ffffff;
            font-weight: bold;
        }}
        QTabWidget::pane {{
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 18px;
            background: rgba(255, 255, 255, 0.10);
            margin-top: 4px;
        }}
        QTabBar::tab {{
            background: rgba(255, 255, 255, 0.16);
            color: #ffffff;
            border-radius: 12px;
            padding: 7px 13px;
            margin: 2px;
        }}
        QTabBar::tab:selected {{
            background: rgba(255, 255, 255, 0.34);
            font-weight: bold;
        }}
        QTextEdit, QPlainTextEdit, QListWidget, QTableWidget {{
            background: #ffffff;
            color: #1c1c1e;
            border: 1px solid #d1d1d6;
            border-radius: 10px;
        }}
        QTableWidget::item {{ padding: 4px; }}
        QHeaderView::section {{
            background: #e5e5ea;
            color: #1c1c1e;
            border: none;
            padding: 5px;
        }}
        QProgressBar {{
            background: #e5e5ea;
            border-radius: 8px;
            text-align: center;
        }}
        QProgressBar::chunk {{ background: #30d158; border-radius: 8px; }}
        QLabel#iosBanner {{
            background: rgba(255, 59, 48, 0.28);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.28);
            border-radius: 12px;
            padding: 8px 10px;
            font-weight: bold;
        }}
        QMenuBar {{ background: rgba(0, 0, 0, 0.24); color: #ffffff; }}
        QMenuBar::item:selected {{ background: rgba(255, 255, 255, 0.22); }}
        QMenu {{ background: #f2f2f7; color: #1c1c1e; border-radius: 10px; }}
    """)


class DynamicIsland(QFrame):
    """灵动岛：空闲显示状态提示，任务运行时实时显示阶段与进度。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("iosIsland")
        self.setFixedSize(320, 34)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(8)

        self.dot = QLabel()
        self.dot.setObjectName("islandDot")
        layout.addWidget(self.dot)

        self.title = QLabel(tr("等待任务"))
        self.title.setObjectName("islandTitle")
        self.title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title, 1)

        self.percent = QLabel("")
        self.percent.setObjectName("islandPercent")
        layout.addWidget(self.percent)

        self._idle_text = tr("等待任务")
        self._pulse_on = False
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._pulse)

    def set_idle_text(self, text: str) -> None:
        self._idle_text = text or tr("等待任务")
        if not self._timer.isActive():
            self.title.setText(self._idle_text)

    def set_task(self, title: str, phase: str = "", percent: int | None = None) -> None:
        """任务开始 / 进行中：灵动岛显示任务名、阶段和百分比。"""
        parts = [part for part in (title, phase) if part]
        self.title.setText(" · ".join(parts) if parts else self._idle_text)
        self.percent.setText(f"{max(0, min(100, int(percent)))}%" if percent is not None else "")
        self.dot.setObjectName("islandDotActive")
        self.dot.style().unpolish(self.dot)
        self.dot.style().polish(self.dot)
        if not self._timer.isActive():
            self._timer.start(650)

    def clear_task(self, text: str | None = None) -> None:
        """任务结束：恢复空闲状态。"""
        self._timer.stop()
        self.title.setText(text or self._idle_text)
        self.percent.setText("")
        self.dot.setObjectName("islandDot")
        self.dot.setStyleSheet("")
        self.dot.style().unpolish(self.dot)
        self.dot.style().polish(self.dot)

    def _pulse(self) -> None:
        self._pulse_on = not self._pulse_on
        self.dot.setStyleSheet(
            "background: #30d158;" if self._pulse_on else "background: #1a8f45;"
        )


class _StatusBar(QWidget):
    """顶部状态栏：时间 + 居中灵动岛 + 信号电量。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 2, 6, 2)

        self.time_label = QLabel()
        self.time_label.setObjectName("iosStatusTime")
        layout.addWidget(self.time_label)

        layout.addStretch(1)
        self.island = DynamicIsland(self)
        layout.addWidget(self.island)
        layout.addStretch(1)

        right = QLabel("●●●  Wi-Fi  87%")
        right.setObjectName("iosStatusRight")
        layout.addWidget(right)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)
        self._tick()

    def _tick(self) -> None:
        self.time_label.setText(datetime.now().strftime("%H:%M"))


class HomeScreen(QWidget):
    """iOS 风格主屏幕。所有按钮只发射信号，不执行业务操作。"""

    navigate = pyqtSignal(int)
    quick = pyqtSignal(str)

    def __init__(
        self,
        entries: Iterable[Mapping[str, object]],
        status_provider: Callable[[], str] | None = None,
        parent: QWidget | None = None,
        status_bar: "_StatusBar | None" = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("iosHome")
        self._status_provider = status_provider

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 10)
        root.setSpacing(8)

        if status_bar is None:
            self._status_bar = _StatusBar(self)
            root.addWidget(self._status_bar)
        else:
            # 主窗口传入全局状态栏：灵动岛在所有页面都可见
            self._status_bar = status_bar

        widgets = QHBoxLayout()
        widgets.setSpacing(8)

        clock = QFrame()
        clock.setObjectName("iosWidget")
        clock.setFixedHeight(96)
        clock_layout = QVBoxLayout(clock)
        clock_layout.setContentsMargins(16, 12, 16, 10)
        self.clock_label = QLabel()
        self.clock_label.setObjectName("iosClock")
        self.clock_caption = QLabel(tr("时钟"))
        self.clock_caption.setObjectName("iosWidgetCaption")
        clock_layout.addWidget(self.clock_caption)
        clock_layout.addWidget(self.clock_label)
        widgets.addWidget(clock, 1)

        status_widget = QFrame()
        status_widget.setObjectName("iosWidget")
        status_widget.setFixedHeight(96)
        status_layout = QVBoxLayout(status_widget)
        status_layout.setContentsMargins(16, 12, 16, 10)
        self.status_caption = QLabel(tr("系统状态"))
        self.status_caption.setObjectName("iosWidgetCaption")
        self.status_label = QLabel(tr("就绪"))
        self.status_label.setObjectName("iosWidgetStatus")
        self.status_label.setWordWrap(True)
        status_layout.addWidget(self.status_caption)
        status_layout.addWidget(self.status_label)
        widgets.addWidget(status_widget, 2)
        root.addLayout(widgets)

        self._entries = list(entries)
        self._grid = QGridLayout()
        self._grid.setSpacing(10)
        root.addLayout(self._grid)
        self._rebuild_icons()
        root.addStretch(1)

        control = QHBoxLayout()
        control.setSpacing(12)
        self.quick_caption = QLabel(tr("快捷控制"))
        control.addWidget(self.quick_caption)
        self._quick_buttons: dict[str, tuple[QPushButton, str]] = {}
        for action, glyph, label in (
            ("refresh", "🔄", tr("检测")),
            ("drivers", "🛠", tr("驱动")),
            ("log", "📜", tr("日志")),
        ):
            button = QPushButton(f"{glyph}\n{label}")
            button.setObjectName("iosToggle")
            button.setFixedSize(56, 56)
            button.clicked.connect(lambda _=False, a=action: self.quick.emit(a))
            self._quick_buttons[action] = (button, glyph)
            control.addWidget(button)
        control.addStretch(1)
        root.addLayout(control)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)
        self._tick()

    # ---------- 灵动岛任务显示接口 ----------

    @property
    def island(self) -> DynamicIsland:
        return self._status_bar.island

    def set_task(self, title: str, phase: str = "", percent: int | None = None) -> None:
        self._status_bar.island.set_task(title, phase, percent)

    def clear_task(self, text: str | None = None) -> None:
        self._status_bar.island.clear_task(text)

    def set_entries(self, entries: Iterable[Mapping[str, object]]) -> None:
        """语言切换后刷新图标文字，不重建整个窗口。"""
        self._entries = list(entries)
        self._rebuild_icons()

    def set_quick_labels(self, labels: Mapping[str, str]) -> None:
        for action, (button, glyph) in self._quick_buttons.items():
            button.setText(f"{glyph}\n{labels.get(action, '')}")

    def retranslate(
        self,
        *,
        entries: Iterable[Mapping[str, object]],
        captions: Mapping[str, str] | None = None,
        quick_labels: Mapping[str, str] | None = None,
        status_provider: Callable[[], str] | None = None,
    ) -> None:
        """iOS 项目使用原地换文案，避免整窗重建丢失设备状态。"""
        if status_provider is not None:
            self._status_provider = status_provider
        values = captions or {}
        self.clock_caption.setText(values.get("clock", tr("时钟")))
        self.status_caption.setText(values.get("status", tr("系统状态")))
        self.quick_caption.setText(values.get("quick", tr("快捷控制")))
        self._status_bar.island.set_idle_text(values.get("island", tr("等待任务")))
        self.set_entries(entries)
        self.set_quick_labels(quick_labels or {})
        self._tick()

    def _rebuild_icons(self) -> None:
        while self._grid.count():
            item = self._grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        for i, entry in enumerate(self._entries):
            button = QPushButton(f"{entry['glyph']}\n{entry['label']}")
            button.setObjectName("iosIcon")
            button.setFixedSize(66, 72)
            button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            action = entry.get("action")
            if action:
                button.clicked.connect(
                    lambda _=False, a=str(action): self.quick.emit(a)
                )
            else:
                button.clicked.connect(
                    lambda _=False, idx=int(entry["index"]): self.navigate.emit(idx)
                )
            self._grid.addWidget(button, i // 4, i % 4, Qt.AlignHCenter)

    def _tick(self) -> None:
        self.clock_label.setText(datetime.now().strftime("%H:%M:%S"))
        text = ""
        if self._status_provider is not None:
            try:
                text = self._status_provider() or ""
            except Exception:
                text = ""
        self.status_label.setText(text or tr("就绪"))
