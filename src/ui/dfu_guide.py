"""DFU 模式图文分步引导（文本版，随界面语言切换）。"""

from __future__ import annotations

from typing import Dict, List, Tuple

from PyQt5.QtWidgets import QComboBox, QLabel, QTextBrowser, QVBoxLayout, QWidget

from ..utils.i18n import tr

# 保存中文原文作为键，渲染时再翻译，避免 import 时把语言冻结。
_FAMILIES: List[Tuple[str, str]] = [
    ("iphone8", "iPhone 8 及更新机型"),
    ("iphone7", "iPhone 7 / 7 Plus"),
    ("iphone6s", "iPhone 6s 及更早机型"),
    ("ipad_home", "iPad（带 Home 键）/ 老款 iPad mini"),
    ("ipad_no_home", "iPad Pro / iPad Air / 新款 iPad mini（无 Home 键）"),
]

_STEPS: Dict[str, List[str]] = {
    "iphone8": [
        "1. 关闭设备。",
        "2. 快速按下并松开「音量 +」。",
        "3. 快速按下并松开「音量 -」。",
        "4. 长按侧边按钮，直到工具识别到 DFU 模式。",
        "5. 屏幕应保持全黑；若出现 Apple Logo，请重新操作。",
    ],
    "iphone7": [
        "1. 关闭设备。",
        "2. 同时长按「音量 -」与侧边按钮。",
        "3. 屏幕变黑后立即松开侧边按钮，继续按住「音量 -」约 5 秒。",
        "4. 屏幕应保持全黑；若出现 Apple Logo，请重新操作。",
    ],
    "iphone6s": [
        "1. 关闭设备。",
        "2. 同时长按 Home 键与侧边（或顶部）按钮 10 秒。",
        "3. 松开侧边（或顶部）按钮，继续按住 Home 键约 5 秒。",
        "4. 屏幕应保持全黑；若出现 Apple Logo，请重新操作。",
    ],
    "ipad_home": [
        "1. 用 USB 将 iPad 连接到电脑，先关闭设备。",
        "2. 长按 Home 键，保持按住的同时将 iPad 连接到电脑。",
        "3. 继续按住 Home 键约 10 秒，直到工具识别到 DFU 模式。",
        "4. 屏幕应保持全黑；若出现 Apple Logo 或恢复模式图标，请重新操作。",
    ],
    "ipad_no_home": [
        "1. 关闭 iPad，并确认已连接 USB 数据线。",
        "2. 长按顶部按钮 10 秒。",
        "3. 保持按住顶部按钮，同时按住音量减按钮 5 秒。",
        "4. 松开音量减按钮，继续按住顶部按钮直到工具识别到 DFU 模式。",
        "5. 屏幕应保持全黑；若出现 Apple Logo，请重新操作。",
    ],
}


class DfuGuide(QWidget):
    """按机型系列展示 DFU 进入步骤。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.family_combo = QComboBox(self)
        for key, label in _FAMILIES:
            self.family_combo.addItem(tr(label), key)
        self.hint = QLabel(tr("DFU 进入步骤会随机型变化，请严格按图示操作。"))
        self.hint.setWordWrap(True)
        self.view = QTextBrowser(self)
        self.family_combo.currentIndexChanged.connect(self.render)
        layout = QVBoxLayout(self)
        layout.addWidget(self.hint)
        layout.addWidget(self.family_combo)
        layout.addWidget(self.view)
        self.render()

    def render(self) -> None:
        key = self.family_combo.currentData() or "iphone8"
        self.view.setPlainText("\n\n".join(tr(step) for step in _STEPS.get(key, [])))

    def refresh_text(self) -> None:
        """语言切换时重建控件，保证步骤文本同步。"""
        current = self.family_combo.currentData()
        self.family_combo.blockSignals(True)
        self.family_combo.clear()
        for key, label in _FAMILIES:
            self.family_combo.addItem(tr(label), key)
        index = self.family_combo.findData(current)
        self.family_combo.setCurrentIndex(max(index, 0))
        self.family_combo.blockSignals(False)
        self.hint.setText(tr("DFU 进入步骤会随机型变化，请严格按图示操作。"))
        self.render()
