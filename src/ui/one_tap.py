"""一键刷机：串联检测、签名查询、下载、校验、备份与刷机。

支持 iOS 1 ~ 最新版（iOS 27）以及 iPad / iPadOS 全系列。
用户选择目标版本后，系统根据设备型号、当前系统、Apple 签名状态和电量
给出明确兼容性结论；安全门控、二次确认、官方固件校验完全复用现有实现。
"""

from __future__ import annotations

from typing import Callable, List, Optional

from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QLabel, QListWidget, QProgressBar,
    QPushButton, QVBoxLayout, QWidget,
)

from ..core.backup import BackupManager
from ..core.compatibility import (
    IOS_VERSIONS, CompatResult, check_device, is_ipad, version_label,
)
from ..core.device import DeviceDetector, DeviceInfo
from ..core.flash import FlashEngine
from ..core.firmware import FirmwareInfo, FirmwareManager
from ..core.safety import MODE_ERASE, MODE_PRESERVE, SafetyGuard
from ..utils.errors import explain_error
from ..utils.i18n import LANG_EN, get_language, tr

# (数据, 中文标签, 英文标签) —— 切换语言时原地重建文字，不改变用户选择
DEVICE_GENERATIONS = (
    ("auto", "自动检测（推荐）", "Auto-detect (recommended)"),
    ("iphone", "iPhone 全系列", "All iPhone models"),
    ("iphone_duo", "iPhone Duo（折叠屏）", "iPhone Duo (foldable)"),
    ("ipad", "iPad 全系列（iPadOS）", "All iPad models (iPadOS)"),
    ("ipad_air", "iPad Air", "iPad Air"),
    ("ipad_pro", "iPad Pro", "iPad Pro"),
    ("ipad_mini", "iPad mini", "iPad mini"),
)

IOS_GENERATIONS = tuple((value, zh, en) for value, zh, en, _major in IOS_VERSIONS)


def _generation_matches(selection: str, info: DeviceInfo) -> bool:
    """用户选择的设备代际与实际设备是否一致（仅提示，不阻止按实际机型继续）。"""
    if selection == "auto":
        return True
    product = (info.product_type or "").lower()
    model = (info.model_name or "").lower()
    if selection == "iphone":
        return product.startswith("iphone") and "duo" not in product
    if selection == "iphone_duo":
        return "duo" in product or "duo" in model
    if selection == "ipad":
        return is_ipad(product)
    if selection == "ipad_air":
        return is_ipad(product) and "air" in model
    if selection == "ipad_pro":
        return is_ipad(product) and "pro" in model
    if selection == "ipad_mini":
        return is_ipad(product) and "mini" in model
    return True


class PipelineWorker(QThread):
    """在后台串行执行一键刷机全流程，所有 UI 更新通过信号转发。"""

    stage = pyqtSignal(str, str, int)
    finished_ok = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(
        self,
        detector: DeviceDetector,
        firmware_manager: FirmwareManager,
        engine: FlashEngine,
        guard: SafetyGuard,
        backups: BackupManager,
        *,
        device_generation: str,
        ios_generation: str,
        mode: str,
        auto_backup: bool,
        battery_ack: bool,
    ) -> None:
        super().__init__()
        self.detector = detector
        self.firmware_manager = firmware_manager
        self.engine = engine
        self.guard = guard
        self.backups = backups
        self.device_generation = device_generation
        self.ios_generation = ios_generation
        self.mode = mode
        self.auto_backup = auto_backup
        self.battery_ack = battery_ack

    def _emit(self, title: str, phase: str = "", percent: int | None = None) -> None:
        self.stage.emit(title, phase, -1 if percent is None else int(percent))

    def _on_download_progress(self, downloaded: int, total: int, speed: float) -> None:
        percent = int(downloaded * 100 / total) if total else 0
        self._emit(tr("下载固件"), tr("Apple 官方 CDN"), min(percent, 99))

    def _on_flash_line(self, line: str) -> None:
        phase = self.engine.phase_from_line(line)
        if phase:
            self._emit(tr("刷入固件"), phase, -1)

    def _pick_firmware(self, firmwares: List[FirmwareInfo]) -> FirmwareInfo:
        if self.ios_generation == "latest":
            return firmwares[0]
        for item in firmwares:
            if item.version.split(".", 1)[0] == self.ios_generation:
                return item
        raise RuntimeError(
            tr("当前签名版本中没有 iOS %s，请改选其他代际。") % self.ios_generation
        )

    def run(self) -> None:
        try:
            self._emit(tr("检测设备"), tr("读取设备信息"), 5)
            info = self.detector.detect()
            if not info or not info.udid or not info.mode:
                raise RuntimeError(tr("未检测到设备，请连接设备并信任此电脑。"))

            model = info.model_name or info.product_type or tr("已连接设备")
            self._emit(tr("检测设备"), model, 12)
            if is_ipad(info.product_type):
                self._emit(tr("检测设备"), tr("已识别为 iPad，将使用官方 iPadOS IPSW"), 14)

            if not _generation_matches(self.device_generation, info):
                self._emit(tr("检测设备"), tr("所选代际与实际机型不一致，按实际机型继续"), 15)

            self._emit(tr("查询签名"), tr("Apple 签名状态"), 20)
            firmwares = self.firmware_manager.query_signed(info.product_type)
            compat = check_device(info, self.ios_generation, [f.version for f in firmwares])
            if not compat.ok:
                raise RuntimeError(tr("设备不兼容：") + compat.text)
            for warning in compat.warnings:
                self._emit(tr("兼容性提示"), warning, -1)
            if not firmwares:
                raise RuntimeError(tr("该机型暂无可刷的官方签名固件。"))
            firmware = self._pick_firmware(firmwares)
            self._emit(tr("查询签名"), firmware.version, 30)

            self._emit(tr("下载固件"), tr("Apple 官方 CDN"), 30)
            ipsw = self.firmware_manager.download(firmware, progress=self._on_download_progress)

            self._emit(tr("校验固件"), tr("SHA1 校验"), 60)
            ok, _ = self.firmware_manager.verify_local(ipsw, firmware.sha1)
            if not ok:
                raise RuntimeError(tr("固件 SHA1 与官方不一致，禁止刷机。"))

            backup_done = True
            if self.auto_backup and info.udid:
                self._emit(tr("创建备份"), tr("备份设备数据"), 65)
                _, command = self.backups.create_backup(
                    info.udid, info.product_type or "device"
                )
                backup_done = bool(command.ok)
                if not backup_done:
                    raise RuntimeError(tr("备份失败，已中止一键刷机。"))

            decision = self.guard.preflight(
                info, firmware, True, self.mode, backup_done, self.battery_ack
            )
            if not decision.allowed:
                raise RuntimeError(tr("安全门控拦截：") + "；".join(decision.reasons))

            plan = self.engine.build_plan(info, firmware, ipsw, self.mode, True)
            self._emit(tr("刷入固件"), firmware.version, 70)
            result = self.engine.execute(plan, on_line=self._on_flash_line)
            if not result.ok:
                raise RuntimeError(explain_error(result.output))

            self._emit(tr("一键刷机完成"), tr("设备正在重启"), 100)
            self.finished_ok.emit(result)
        except Exception as exc:
            self.failed.emit(f"{type(exc).__name__}: {exc}")


class OneTapPage(QWidget):
    """一键刷机页面：版本/设备选择、兼容性提示与阶段进度。"""

    stage = pyqtSignal(str, str, int)
    task_done = pyqtSignal(str)

    def __init__(
        self,
        detector: DeviceDetector,
        firmware_manager: FirmwareManager,
        engine: FlashEngine,
        guard: SafetyGuard,
        backups: BackupManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.detector = detector
        self.firmware_manager = firmware_manager
        self.engine = engine
        self.guard = guard
        self.backups = backups
        self.device_provider: Callable[[], DeviceInfo] | None = None
        self.signed_provider: Callable[[], List[str]] | None = None
        self._worker: Optional[PipelineWorker] = None
        self._compat: Optional[CompatResult] = None

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(10)

        title = QLabel(tr("一键刷机"))
        title.setStyleSheet("color:#ffffff;font-size:20px;font-weight:bold;")
        root.addWidget(title)

        intro = QLabel(
            tr("从 iOS 1 到最新版（含 iPadOS）选择目标系统。工具会按设备型号、当前系统与 Apple 签名状态判断是否可刷；仅使用 Apple 官方 IPSW，不绕过签名或激活锁。")
        )
        intro.setWordWrap(True)
        intro.setObjectName("glassLabel")
        root.addWidget(intro)

        selectors = QHBoxLayout()
        selectors.setSpacing(12)

        self.device_label = QLabel(tr("设备代际"))
        self.device_label.setObjectName("glassLabel")
        self.device_combo = QComboBox()
        self.device_combo.setObjectName("glassCombo")
        self._fill_combo(self.device_combo, DEVICE_GENERATIONS)
        self.device_combo.currentIndexChanged.connect(self.refresh_compatibility)
        selectors.addWidget(self.device_label)
        selectors.addWidget(self.device_combo, 1)

        self.ios_label = QLabel(tr("iOS / iPadOS 版本"))
        self.ios_label.setObjectName("glassLabel")
        self.ios_combo = QComboBox()
        self.ios_combo.setObjectName("glassCombo")
        self._fill_combo(self.ios_combo, IOS_GENERATIONS)
        self.ios_combo.setCurrentIndex(max(self.ios_combo.findData("latest"), 0))
        self.ios_combo.currentIndexChanged.connect(self.refresh_compatibility)
        selectors.addWidget(self.ios_label)
        selectors.addWidget(self.ios_combo, 1)
        root.addLayout(selectors)

        self.compat_label = QLabel(tr("等待设备检测结果"))
        self.compat_label.setWordWrap(True)
        self.compat_label.setObjectName("glassLabel")
        root.addWidget(self.compat_label)

        mode_row = QHBoxLayout()
        self.mode_label = QLabel(tr("工作模式"))
        self.mode_label.setObjectName("glassLabel")
        self.mode_combo = QComboBox()
        self.mode_combo.setObjectName("glassCombo")
        self.mode_combo.addItem(tr("保资料升级"), MODE_PRESERVE)
        self.mode_combo.addItem(tr("完整刷机（清空设备）"), MODE_ERASE)
        mode_row.addWidget(self.mode_label)
        self.backup_check = QCheckBox(tr("刷机前自动备份（推荐）"))
        self.backup_check.setChecked(True)
        self.backup_check.setStyleSheet("color:#ffffff;")
        self.battery_check = QCheckBox(tr("我已确认电量充足"))
        self.battery_check.setStyleSheet("color:#ffffff;")
        mode_row.addWidget(self.mode_combo, 1)
        mode_row.addWidget(self.backup_check)
        mode_row.addWidget(self.battery_check)
        root.addLayout(mode_row)

        self.start_button = QPushButton(tr("开始一键刷机"))
        self.start_button.setObjectName("glassButton")
        self.start_button.setMinimumHeight(38)
        self.start_button.clicked.connect(self.start)
        root.addWidget(self.start_button)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        root.addWidget(self.progress)

        stage_title = QLabel(tr("阶段进度"))
        stage_title.setObjectName("glassLabel")
        root.addWidget(stage_title)
        self.stage_list = QListWidget()
        self.stage_list.setMaximumHeight(160)
        root.addWidget(self.stage_list)
        root.addStretch(1)

    # ---------- 文案与兼容性 ----------

    @staticmethod
    def _fill_combo(combo: QComboBox, options: tuple) -> None:
        current = combo.currentData()
        english = get_language() == LANG_EN
        combo.blockSignals(True)
        combo.clear()
        for data, zh, en in options:
            combo.addItem(en if english else zh, data)
        index = combo.findData(current)
        if index >= 0:
            combo.setCurrentIndex(index)
        combo.blockSignals(False)

    def retranslate(self) -> None:
        """语言切换后原地更新全部文字，保留用户已选代际。"""
        self._fill_combo(self.device_combo, DEVICE_GENERATIONS)
        self._fill_combo(self.ios_combo, IOS_GENERATIONS)
        self.device_label.setText(tr("设备代际"))
        self.ios_label.setText(tr("iOS / iPadOS 版本"))
        self.mode_label.setText(tr("工作模式"))
        self.mode_combo.setItemText(0, tr("保资料升级"))
        self.mode_combo.setItemText(1, tr("完整刷机（清空设备）"))
        self.backup_check.setText(tr("刷机前自动备份（推荐）"))
        self.battery_check.setText(tr("我已确认电量充足"))
        self.start_button.setText(tr("开始一键刷机"))
        self.refresh_compatibility()

    def refresh_compatibility(self) -> None:
        """根据主窗口设备快照与已查询的签名版本刷新兼容性提示。"""
        device = self.device_provider() if self.device_provider else None
        signed = self.signed_provider() if self.signed_provider else None
        result = check_device(device, self.ios_combo.currentData(), signed) if device else None
        self._compat = result
        if result is None:
            self.compat_label.setText(tr("等待设备检测结果"))
            self.compat_label.setStyleSheet("color:#dce8ff;")
        else:
            self.compat_label.setText(tr("兼容性：") + result.text)
            colors = {"ok": "#a8dfb6", "warn": "#ffd98a", "block": "#ff9d9d"}
            self.compat_label.setStyleSheet(
                f"color:{colors.get(result.level, '#ffffff')};font-weight:bold;"
            )

    # ---------- 流程 ----------

    def start(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        if self._compat is not None and not self._compat.ok:
            self.task_done.emit(tr("设备不兼容：") + self._compat.text)
            return

        mode = self.mode_combo.currentData()
        target = version_label(self.ios_combo.currentData())
        mode_text = tr("保资料升级") if mode == MODE_PRESERVE else tr("完整刷机（清空设备）")
        message = tr("即将自动检测设备并刷入 %s（%s），过程中请勿断开 USB。") % (target, mode_text)
        if not self.guard.confirm(tr("一键刷机"), message, tr("确认执行")):
            return
        if mode == MODE_ERASE and not self.guard.confirm_erase(target):
            return

        self.stage_list.clear()
        self.progress.setValue(0)
        self.start_button.setEnabled(False)
        worker = PipelineWorker(
            self.detector, self.firmware_manager, self.engine, self.guard, self.backups,
            device_generation=self.device_combo.currentData(),
            ios_generation=self.ios_combo.currentData(),
            mode=mode,
            auto_backup=self.backup_check.isChecked(),
            battery_ack=self.battery_check.isChecked(),
        )
        worker.stage.connect(self._on_stage)
        worker.finished_ok.connect(
            lambda _: self._finish(tr("一键刷机完成，设备正在重启。"))
        )
        worker.failed.connect(lambda message: self._finish(tr("任务失败") + "：" + message))
        self._worker = worker
        worker.finished.connect(lambda: self._clear_worker(worker))
        worker.start()

    def _on_stage(self, title: str, phase: str, percent: int) -> None:
        parts = [part for part in (title, phase) if part]
        text = " · ".join(parts)
        self.stage_list.addItem(text)
        self.stage_list.scrollToBottom()
        if percent >= 0:
            self.progress.setValue(percent)
        value = None if percent < 0 else percent
        self.stage.emit(title, phase, -1 if value is None else value)

    def _finish(self, message: str) -> None:
        self.start_button.setEnabled(True)
        self.stage_list.addItem(message)
        self.stage_list.scrollToBottom()
        self.task_done.emit(message)

    def _clear_worker(self, worker: PipelineWorker) -> None:
        if self._worker is worker:
            self._worker = None
