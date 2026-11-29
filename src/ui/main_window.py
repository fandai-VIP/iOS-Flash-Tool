"""主窗口：设备、固件、备份、刷机、DFU、日志六页。"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional

from PyQt5.QtCore import pyqtSlot
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QGroupBox, QHBoxLayout,
    QInputDialog, QLabel, QListWidget, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QTabWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from ..core.backup import BackupManager, BackupFile
from ..core.device import DeviceDetector, DeviceInfo, is_ipad, mode_text
from ..core.flash import FlashEngine, FlashPlan
from ..core.firmware import FirmwareInfo, FirmwareManager
from ..core.safety import MODE_ERASE, MODE_PRESERVE, SafetyGuard
from ..utils.config import Config
from ..utils.errors import explain_error
from ..utils.i18n import (
    LANG_EN, LANG_ZH, get_language, load_from_config, save_to_config, set_language, tr,
)
from ..utils.logger import get_logger
from .dfu_guide import DfuGuide
from .backdrop import BackdropWidget
from .ios_home import HomeScreen, WALLPAPER, _StatusBar, apply_ios_style
from .one_tap import OneTapPage
from .widgets import DeviceCard, LogPane, QtLogHandler, TaskWorker

log = get_logger("ui")


class MainWindow(QMainWindow):
    """所有危险操作都必须经过 SafetyGuard。"""

    def __init__(self) -> None:
        super().__init__()
        self.resize(1080, 800)
        self.setMinimumSize(940, 680)

        self.config = Config()
        load_from_config(self.config)
        self.setWindowTitle(tr("iOS Flash Tool（iOS 刷机工具）"))

        self.guard = SafetyGuard(self.config, confirmer=self._confirm)
        self.detector = DeviceDetector()
        self.firmware_manager = FirmwareManager()
        self.backups = BackupManager()
        self.engine = FlashEngine(guard=self.guard, config=self.config, backup_manager=self.backups)

        self.device = DeviceInfo()
        self.firmwares: List[FirmwareInfo] = []
        self.selected_firmware: Optional[FirmwareInfo] = None
        self.ipsw_path: Optional[Path] = None
        self.verified = False
        self.backup_done = False
        self.battery_ack = False
        self.plan: Optional[FlashPlan] = None
        self._workers: List[TaskWorker] = []
        self._log_handler: Optional[QtLogHandler] = None
        self._backup_files: List[BackupFile] = []

        self._build_ui()
        self._install_log_bridge()
        self._update_gates()

        if self.config.get("first_run", True):
            QMessageBox.warning(
                self, tr("免责声明"),
                tr("刷机有风险，操作不当可能导致设备变砖或数据永久丢失。\n\n"
                   "本软件仅用于技术交流，作者不对任何设备损坏或数据丢失承担责任。\n"
                   "使用前请完整阅读 docs/免责声明.md，并自行备份重要数据。"),
            )
            self.config.set("first_run", False)
            self.config.save()

    # ---------- 界面构建 ----------

    def _build_ui(self) -> None:
        menu = self.menuBar().addMenu(tr("工具"))
        menu.addAction(tr("进入恢复模式"), self._enter_recovery)
        menu.addAction(tr("退出恢复模式"), self._exit_recovery)

        central = BackdropWidget(WALLPAPER, self, fallback="#0b1020")
        central.setObjectName("iosCentral")
        self.setCentralWidget(central)
        apply_ios_style(QApplication.instance())
        root = QVBoxLayout(central)

        # 全局状态栏：灵动岛在所有页面实时显示任务进度
        self.global_status = _StatusBar(central)
        root.addWidget(self.global_status)

        self.banner = QLabel(
            tr("⚠ 免责声明：刷机有风险！本工具仅使用苹果官方 IPSW，不提供越狱、绕 ID、破解激活等违规功能。")
        )
        self.banner.setWordWrap(True)
        self.banner.setObjectName("iosBanner")
        root.addWidget(self.banner)

        toolbar = QHBoxLayout()
        self.mode_label = QLabel(tr("工作模式："))
        self.mode_label.setObjectName("glassLabel")
        self.mode_combo = QComboBox()
        self.mode_combo.setObjectName("glassCombo")
        self.mode_combo.addItem(tr("保资料升级"), MODE_PRESERVE)
        self.mode_combo.addItem(tr("完整刷机（清空设备）"), MODE_ERASE)
        index = self.mode_combo.findData(self.config.get("flash_mode", MODE_PRESERVE))
        self.mode_combo.setCurrentIndex(max(index, 0))
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)

        self.lang_label = QLabel(tr("语言："))
        self.lang_label.setObjectName("glassLabel")
        self.lang_combo = QComboBox()
        self.lang_combo.setObjectName("glassCombo")
        self.lang_combo.addItem(tr("中文"), LANG_ZH)
        self.lang_combo.addItem("English", LANG_EN)
        self.lang_combo.setCurrentIndex(self.lang_combo.findData(get_language()))
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)

        self.rescan_button = QPushButton(tr("重新检测设备"))
        self.rescan_button.setObjectName("glassButton")
        self.rescan_button.clicked.connect(self._detect)
        toolbar.addWidget(self.mode_label)
        toolbar.addWidget(self.mode_combo)
        toolbar.addWidget(self.lang_label)
        toolbar.addWidget(self.lang_combo)
        toolbar.addStretch(1)
        toolbar.addWidget(self.rescan_button)
        root.addLayout(toolbar)

        self.tabs = QTabWidget()
        self.home = HomeScreen(
            entries=[
                {"glyph": "📱", "label": tr("设备"), "index": 1},
                {"glyph": "📦", "label": tr("固件"), "index": 2},
                {"glyph": "💾", "label": tr("备份"), "index": 3},
                {"glyph": "⚡", "label": tr("刷机"), "index": 4},
                {"glyph": "📖", "label": "DFU", "index": 5},
                {"glyph": "📜", "label": tr("日志"), "index": 6},
                {"glyph": "🚀", "label": tr("一键刷机"), "index": 7},
                {"glyph": "🔄", "label": tr("检测"), "action": "refresh"},
            ],
            status_provider=lambda: (
                tr("iPadOS 官方固件模式")
                if is_ipad(self.device.product_type) else tr("iOS 官方固件模式")
            ),
            status_bar=self.global_status,
        )
        self.home.navigate.connect(self.tabs.setCurrentIndex)
        self.home.quick.connect(self._on_quick_action)
        self.tabs.addTab(self.home, tr("主屏幕"))
        self.tabs.addTab(self._device_page(), tr("设备与驱动"))
        self.tabs.addTab(self._firmware_page(), tr("固件与签名"))
        self.tabs.addTab(self._backup_page(), tr("备份管理"))
        self.tabs.addTab(self._flash_page(), tr("刷机"))
        self.dfu_guide = DfuGuide()
        self.tabs.addTab(self.dfu_guide, tr("DFU 指南"))
        self.log_pane = LogPane()
        self.tabs.addTab(self.log_pane, tr("日志"))
        self.one_tap = OneTapPage(
            self.detector, self.firmware_manager, self.engine, self.guard, self.backups
        )
        self.one_tap.device_provider = lambda: self.device
        self.one_tap.signed_provider = (
            lambda: [item.version for item in self.firmwares] if self.firmwares else None
        )
        self.one_tap.refresh_compatibility()
        self.tabs.addTab(self.one_tap, tr("一键刷机"))
        self.one_tap.stage.connect(
            lambda title, phase, percent: self.home.set_task(title, phase, percent)
        )
        self.one_tap.task_done.connect(lambda message: self.home.clear_task(message))
        root.addWidget(self.tabs)

    def _device_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.device_card = DeviceCard()
        self.driver_label = QLabel("")
        self.driver_label.setWordWrap(True)
        self.detect_button = QPushButton(tr("检测"))
        self.detect_button.clicked.connect(self._detect)
        self.driver_button = QPushButton(tr("检测并修复驱动"))
        self.driver_button.clicked.connect(self._check_driver)
        self.recovery_button = QPushButton(tr("进入恢复模式"))
        self.recovery_button.clicked.connect(self._enter_recovery)
        self.exit_recovery_button = QPushButton(tr("退出恢复模式"))
        self.exit_recovery_button.clicked.connect(self._exit_recovery)
        row = QHBoxLayout()
        row.addWidget(self.detect_button)
        row.addWidget(self.driver_button)
        row.addWidget(self.recovery_button)
        row.addWidget(self.exit_recovery_button)
        layout.addWidget(self.device_card)
        layout.addWidget(self.driver_label)
        layout.addLayout(row)
        layout.addStretch(1)
        return page

    def _firmware_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.firmware_table = QTableWidget(0, 5)
        self.firmware_table.setHorizontalHeaderLabels([
            tr("版本"), tr("构建号"), tr("大小"), tr("状态"), tr("固件来源"),
        ])
        self.firmware_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.firmware_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.firmware_status = QLabel("")
        self.firmware_status.setWordWrap(True)
        self.query_button = QPushButton(tr("查询签名状态"))
        self.query_button.clicked.connect(self._query_signing)
        self.download_button = QPushButton(tr("下载所选固件"))
        self.download_button.clicked.connect(self._download_selected)
        self.import_button = QPushButton(tr("导入本地 IPSW"))
        self.import_button.clicked.connect(self._import_local)
        self.verify_button = QPushButton(tr("校验本地固件"))
        self.verify_button.clicked.connect(self._verify_firmware)
        row = QHBoxLayout()
        for button in (self.query_button, self.download_button, self.import_button, self.verify_button):
            row.addWidget(button)
        layout.addWidget(self.firmware_table)
        layout.addWidget(self.firmware_status)
        layout.addLayout(row)
        return page

    def _backup_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        group = QGroupBox(tr("备份目录"))
        group_layout = QVBoxLayout(group)
        self.backup_list = QListWidget()
        self.backup_file_list = QListWidget()
        group_layout.addWidget(self.backup_list)
        group_layout.addWidget(self.backup_file_list)
        layout.addWidget(group)

        self.backup_status = QLabel("")
        self.backup_status.setWordWrap(True)
        self.backup_now_button = QPushButton(tr("一键整机备份"))
        self.backup_now_button.clicked.connect(self._backup_now)
        self.verify_backup_button = QPushButton(tr("校验备份"))
        self.verify_backup_button.clicked.connect(self._verify_backup)
        self.restore_backup_button = QPushButton(tr("还原备份"))
        self.restore_backup_button.clicked.connect(self._restore_backup)
        self.export_selected_button = QPushButton(tr("导出所选文件"))
        self.export_selected_button.clicked.connect(self._export_file)
        row1 = QHBoxLayout()
        row1.addWidget(self.backup_now_button)
        row1.addWidget(self.verify_backup_button)
        row1.addWidget(self.restore_backup_button)
        row2 = QHBoxLayout()
        row2.addWidget(self.export_selected_button)
        row2.addStretch(1)
        layout.addWidget(self.backup_status)
        layout.addLayout(row1)
        layout.addLayout(row2)
        self._refresh_backup_list()
        self.backup_list.currentRowChanged.connect(self._on_backup_selected)
        return page

    def _flash_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.plan_label = QLabel("")
        self.plan_label.setWordWrap(True)
        self.battery_ack = QCheckBox(tr("无法读取电量，请自行确认电量充足。"))
        self.battery_ack.stateChanged.connect(self._update_gates)
        self.backup_ack = QCheckBox(tr("保资料升级不承诺 100% 保留数据，刷机前必须先备份。"))
        self.backup_ack.stateChanged.connect(self._update_gates)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.flash_output = QPlainTextEdit()
        self.flash_output.setReadOnly(True)
        self.flash_output.setMaximumBlockCount(3000)
        self.build_plan_button = QPushButton(tr("生成刷机计划"))
        self.build_plan_button.clicked.connect(self._build_plan)
        self.start_button = QPushButton(tr("开始刷机"))
        self.start_button.clicked.connect(self._start_flash)
        self.retry_button = QPushButton(tr("重新刷机（救砖）"))
        self.retry_button.clicked.connect(self._retry_flash)
        row = QHBoxLayout()
        row.addWidget(self.build_plan_button)
        row.addWidget(self.start_button)
        row.addWidget(self.retry_button)
        layout.addWidget(self.plan_label)
        layout.addWidget(self.battery_ack)
        layout.addWidget(self.backup_ack)
        layout.addWidget(self.progress)
        layout.addWidget(self.flash_output)
        layout.addLayout(row)
        return page

    # ---------- 语言切换 ----------

    # ---------- iOS 主屏快捷入口 ----------

    def _on_quick_action(self, action: str) -> None:
        """主屏图标与快捷控制只转发到既有功能，不改变安全门控。"""
        if action == "refresh":
            self._detect()
        elif action == "drivers":
            self._check_driver()
        elif action == "log":
            self.tabs.setCurrentIndex(6)

    def _on_language_changed(self) -> None:
        language = self.lang_combo.currentData()
        set_language(language)
        save_to_config(self.config)
        self.setWindowTitle(tr("iOS Flash Tool（iOS 刷机工具）"))
        self._retranslate()

    def _retranslate(self) -> None:
        self.menuBar().actions()[0].setText(tr("工具"))
        self.banner.setText(
            tr("⚠ 免责声明：刷机有风险！本工具仅使用苹果官方 IPSW，不提供越狱、绕 ID、破解激活等违规功能。")
        )
        self.mode_label.setText(tr("工作模式："))
        self.lang_label.setText(tr("语言："))
        self.rescan_button.setText(tr("重新检测设备"))
        self.mode_combo.setItemText(0, tr("保资料升级"))
        self.mode_combo.setItemText(1, tr("完整刷机（清空设备）"))
        self.lang_combo.setItemText(0, tr("中文"))
        self.lang_combo.setItemText(1, "English")

        titles = [tr("主屏幕"), tr("设备与驱动"), tr("固件与签名"), tr("备份管理"),
                  tr("刷机"), tr("DFU 指南"), tr("日志"), tr("一键刷机")]
        for index, title in enumerate(titles):
            self.tabs.setTabText(index, title)

        if hasattr(self, "home"):
            self.home.retranslate(
                entries=[
                    {"glyph": "📱", "label": tr("设备"), "index": 1},
                    {"glyph": "📦", "label": tr("固件"), "index": 2},
                    {"glyph": "💾", "label": tr("备份"), "index": 3},
                    {"glyph": "⚡", "label": tr("刷机"), "index": 4},
                    {"glyph": "📖", "label": "DFU", "index": 5},
                    {"glyph": "📜", "label": tr("日志"), "index": 6},
                    {"glyph": "🚀", "label": tr("一键刷机"), "index": 7},
                    {"glyph": "🔄", "label": tr("检测"), "action": "refresh"},
                ],
                captions={"clock": tr("时钟"), "status": tr("系统状态"),
                          "quick": tr("快捷控制"), "island": tr("等待任务")},
                quick_labels={"refresh": tr("检测"), "drivers": tr("驱动"), "log": tr("日志")},
                status_provider=lambda: (
                tr("iPadOS 官方固件模式")
                if is_ipad(self.device.product_type) else tr("iOS 官方固件模式")
            ),
            )

        self.device_card.set_device(self.device)
        self.driver_label.setText(self._driver_text)
        self.detect_button.setText(tr("检测"))
        self.driver_button.setText(tr("检测并修复驱动"))
        self.recovery_button.setText(tr("进入恢复模式"))
        self.exit_recovery_button.setText(tr("退出恢复模式"))

        self.firmware_table.setHorizontalHeaderLabels([
            tr("版本"), tr("构建号"), tr("大小"), tr("状态"), tr("固件来源"),
        ])
        self._render_firmware_table()
        self.firmware_status.setText(self._firmware_text)
        self.query_button.setText(tr("查询签名状态"))
        self.download_button.setText(tr("下载所选固件"))
        self.import_button.setText(tr("导入本地 IPSW"))
        self.verify_button.setText(tr("校验本地固件"))

        self.backup_status.setText(self._backup_text)
        self.backup_now_button.setText(tr("一键整机备份"))
        self.verify_backup_button.setText(tr("校验备份"))
        self.restore_backup_button.setText(tr("还原备份"))
        self.export_selected_button.setText(tr("导出所选文件"))

        self.battery_ack.setText(tr("无法读取电量，请自行确认电量充足。"))
        self.backup_ack.setText(tr("保资料升级不承诺 100% 保留数据，刷机前必须先备份。"))
        self.build_plan_button.setText(tr("生成刷机计划"))
        self.start_button.setText(tr("开始刷机"))
        self.retry_button.setText(tr("重新刷机（救砖）"))
        self._render_plan()
        self.dfu_guide.refresh_text()
        self.log_pane.refresh_text()
        self.one_tap.retranslate()
        self._update_gates()

    _driver_text = ""
    _firmware_text = ""
    _backup_text = ""

    # ---------- 通用后台任务 ----------

    def _run(self, function, *args, on_success=None, on_error=None,
             task_title: str | None = None, **kwargs) -> None:
        """后台执行任务；传入 task_title 时灵动岛会实时显示阶段与结果。"""
        if task_title and hasattr(self, "home"):
            self.home.set_task(task_title, tr("准备中"), 0)
        worker = TaskWorker(function, *args, **kwargs)

        def on_ok(result) -> None:
            if on_success:
                on_success(result)
            if task_title and hasattr(self, "home"):
                self.home.clear_task()

        def on_fail(message: str) -> None:
            if task_title and hasattr(self, "home"):
                self.home.clear_task(tr("任务失败"))
            (on_error or self._on_task_error)(message)

        worker.finished_ok.connect(on_ok)
        worker.failed.connect(on_fail)
        worker.finished.connect(lambda: self._workers.remove(worker) if worker in self._workers else None)
        self._workers.append(worker)
        worker.start()

    def _on_task_error(self, message: str) -> None:
        self.statusBar().showMessage(message, 10000)
        self.log_pane.append(f"{tr('错误')}: {message}")

    def _install_log_bridge(self) -> None:
        if self._log_handler is None:
            handler = QtLogHandler()
            handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%H:%M:%S"))
            logging.getLogger("ios_flash_tool").addHandler(handler)
            self._log_handler = handler
        try:
            self._log_handler.message.disconnect()
        except (TypeError, RuntimeError):
            pass
        self._log_handler.message.connect(self.log_pane.append)

    @pyqtSlot(str, str, str, result=bool)
    def _confirm(self, title: str, message: str, expected: str) -> bool:
        if expected:
            text, ok = QInputDialog.getText(self, title, f"{message}\n\n{expected}")
            return bool(ok and text.strip() == expected)
        answer = QMessageBox.question(
            self, title, message, QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        return answer == QMessageBox.Yes

    # ---------- 设备 ----------

    def _detect(self) -> None:
        self._run(self.detector.detect, on_success=self._on_device_detected,
                  task_title=tr("检测设备"))

    def _on_device_detected(self, info: DeviceInfo) -> None:
        self.device = info
        self.device_card.set_device(info)
        self.statusBar().showMessage(mode_text(info.mode), 5000)
        self._update_gates()
        self.one_tap.refresh_compatibility()

    def _check_driver(self) -> None:
        self._run(self.detector.check_driver, on_success=self._on_driver_checked,
                  task_title=tr("驱动检测"))

    def _on_driver_checked(self, ok: bool) -> None:
        self._driver_text = tr("Apple Mobile Device Service 正常。") if ok else \
            tr("Apple Mobile Device Service 未运行，请先安装 iTunes 或 Apple 设备驱动。")
        self.driver_label.setText(self._driver_text)

    def _enter_recovery(self) -> None:
        if not self.device.udid:
            self.statusBar().showMessage(tr("未检测到设备。请确认数据线、USB 端口与驱动。"), 8000)
            return
        self._run(self.detector.enter_recovery, self.device.udid,
                  task_title=tr("进入恢复模式"), on_success=lambda result: self.statusBar().showMessage(
                      tr("已进入恢复模式。") if result.ok else result.output, 8000))

    def _exit_recovery(self) -> None:
        self._run(self.detector.exit_recovery,
                  task_title=tr("退出恢复模式"), on_success=lambda result: self.statusBar().showMessage(
                      tr("已退出恢复模式。") if result.ok else result.output, 8000))

    def _on_mode_changed(self) -> None:
        self.config.set("flash_mode", self.mode_combo.currentData())
        self.config.save()
        self._render_plan()
        self._update_gates()

    # ---------- 固件 ----------

    def _query_signing(self) -> None:
        identifier = self.device.product_type
        if not identifier:
            text, ok = QInputDialog.getText(self, tr("查询签名状态"), "ProductType")
            identifier = text.strip() if ok else ""
        if not identifier:
            return
        self._run(self.firmware_manager.query_signed, identifier,
                  task_title=tr("查询签名"), on_success=self._on_firmwares_ready)

    def _on_firmwares_ready(self, firmwares: List[FirmwareInfo]) -> None:
        self.firmwares = firmwares
        self._render_firmware_table()
        self._firmware_text = (
            tr("仅 Apple 官方 IPSW 被接受，禁止修改固件或自定义固件。")
            if firmwares else tr("签名查询失败：%s") % "no signed firmware"
        )
        self.firmware_status.setText(self._firmware_text)
        self.one_tap.refresh_compatibility()

    def _render_firmware_table(self) -> None:
        self.firmware_table.setRowCount(len(self.firmwares))
        for row, item in enumerate(self.firmwares):
            values = [
                item.version,
                item.build,
                f"{item.size / 1024 / 1024:.0f} MB" if item.size else "-",
                tr("已签名") if item.signed else tr("未签名"),
                tr("Apple 官方 CDN"),
            ]
            for column, value in enumerate(values):
                self.firmware_table.setItem(row, column, QTableWidgetItem(value))

    def _selected_firmware(self) -> Optional[FirmwareInfo]:
        row = self.firmware_table.currentRow()
        if 0 <= row < len(self.firmwares):
            return self.firmwares[row]
        return self.selected_firmware

    def _download_selected(self) -> None:
        firmware = self._selected_firmware()
        if not firmware:
            return
        self.firmware_status.setText(tr("正在下载：%s") % firmware.filename)
        self._run(self.firmware_manager.download, firmware,
                  task_title=tr("下载固件"), on_success=lambda path: self._on_downloaded(firmware, path))

    def _on_downloaded(self, firmware: FirmwareInfo, path: Path) -> None:
        self.ipsw_path = Path(path)
        self.selected_firmware = firmware
        self.verified = True
        self._firmware_text = tr("固件下载完成：%s") % path.name
        self.firmware_status.setText(self._firmware_text)
        self._render_plan()
        self._update_gates()

    def _import_local(self) -> None:
        path, selected = QFileDialog.getOpenFileName(
            self, tr("导入本地 IPSW"), "", "IPSW (*.ipsw)"
        )
        if not selected:
            return
        self._run(self.firmware_manager.import_local, Path(path),
                  task_title=tr("导入固件"), on_success=lambda result: self._on_imported(Path(path), result))

    def _on_imported(self, path: Path, result) -> None:
        firmware, ok = result
        matched = next((item for item in self.firmwares
                        if item.version == firmware.version and item.sha1 == firmware.sha1), None)
        if matched:
            self.selected_firmware = matched
            self.ipsw_path = path
            self.verified = ok and matched.signed
        else:
            self.selected_firmware = firmware
            self.ipsw_path = path
            self.verified = False
        self._firmware_text = tr("签名校验通过，固件与苹果官方 SHA1 一致。") if self.verified else \
            tr("未在可刷版本中找到该固件，或 SHA1 与官方不一致。")
        self.firmware_status.setText(self._firmware_text)
        self._render_plan()
        self._update_gates()

    def _verify_firmware(self) -> None:
        firmware = self._selected_firmware()
        if not firmware or not self.ipsw_path:
            self.firmware_status.setText(tr("请先导入本地 IPSW。"))
            return
        self._run(self.firmware_manager.verify_local, self.ipsw_path, firmware.sha1,
                  task_title=tr("校验固件"), on_success=lambda result: self._on_verified(result))

    def _on_verified(self, result) -> None:
        ok, actual = result
        self.verified = bool(ok)
        self._firmware_text = tr("签名校验通过，固件与苹果官方 SHA1 一致。") if ok else \
            tr("固件 SHA1 与官方不一致，禁止刷机。")
        self.firmware_status.setText(self._firmware_text)
        self._update_gates()

    # ---------- 备份 ----------

    def _refresh_backup_list(self) -> None:
        if not hasattr(self, "backup_list"):
            return
        self.backup_list.clear()
        for folder in self.backups.list_backups():
            self.backup_list.addItem(str(folder))
        self._on_backup_selected(self.backup_list.currentRow())

    def _on_backup_selected(self, row: int) -> None:
        if not hasattr(self, "backup_file_list"):
            return
        self.backup_file_list.clear()
        self._backup_files = []
        item = self.backup_list.item(row)
        if not item:
            return
        self._backup_files = self.backups.list_files(Path(item.text()))
        for backup_file in self._backup_files[:500]:
            self.backup_file_list.addItem(backup_file.display)

    def _backup_now(self) -> None:
        if not self.device.udid:
            self.backup_status.setText(tr("备份前请确认设备已解锁并信任此电脑。"))
            return
        self._run(self.backups.create_backup, self.device.udid,
                  self.device.product_type or "device",
                  task_title=tr("创建备份"), on_success=lambda result: self._on_backup_done(result))

    def _on_backup_done(self, result) -> None:
        folder, command = result
        self.backup_done = bool(command.ok)
        self._backup_text = tr("备份完成：%s") % folder if command.ok else command.output
        self.backup_status.setText(self._backup_text)
        self._refresh_backup_list()
        self._update_gates()

    def _selected_backup(self) -> Optional[Path]:
        item = self.backup_list.currentItem()
        return Path(item.text()) if item else None

    def _verify_backup(self) -> None:
        folder = self._selected_backup()
        if not folder:
            return
        self._run(self.backups.verify_backup, folder, on_success=self._on_backup_verified,
                  task_title=tr("校验备份"))

    def _on_backup_verified(self, ok: bool) -> None:
        self._backup_text = tr("备份已通过完整性校验。") if ok else tr("备份完整性校验失败。")
        self.backup_status.setText(self._backup_text)

    def _restore_backup(self) -> None:
        folder = self._selected_backup()
        if not folder or not self.device.udid:
            return
        if not self.guard.confirm(tr("还原备份"), str(folder), tr("确认执行")):
            return
        self._run(self.backups.restore_backup, self.device.udid, folder,
                  task_title=tr("还原备份"), on_success=lambda result: self.backup_status.setText(
                      tr("完成") if result.ok else result.output))

    def _export_file(self) -> None:
        folder = self._selected_backup()
        row = self.backup_file_list.currentRow()
        if not folder or not (0 <= row < len(self._backup_files)):
            return
        target, selected = QFileDialog.getSaveFileName(
            self, tr("导出所选文件"), Path.home().name, "*.*"
        )
        if not selected:
            return
        try:
            self.backups.export_file(folder, self._backup_files[row], Path(target))
            self.backup_status.setText(f"{tr('完成')}: {target}")
        except OSError as exc:
            self.backup_status.setText(str(exc))

    # ---------- 刷机 ----------

    def _render_plan(self) -> None:
        if not hasattr(self, "plan_label"):
            return
        if self.plan is None:
            self.plan_label.setText(tr("刷机计划") + ": -")
            return
        mode_text_value = tr("保资料升级") if self.plan.mode == MODE_PRESERVE else tr("完整刷机（清空设备）")
        self.plan_label.setText(
            f"{tr('刷机计划')}: {mode_text_value}\n"
            f"{tr('机型')}: {self.plan.device.model_name or self.plan.device.product_type}\n"
            f"{tr('官方固件')}: {self.plan.firmware.version} ({self.plan.firmware.build})"
        )

    def _build_plan(self) -> None:
        battery_ack = self.battery_ack.isChecked()
        backup_done = self.backup_done or self.backup_ack.isChecked()
        decision = self.guard.preflight(
            self.device, self.selected_firmware, self.verified,
            self.mode_combo.currentData(), backup_done, battery_ack,
        )
        if not decision.allowed:
            QMessageBox.warning(self, tr("警告"), tr("刷机被安全门控拦截：") + "\n".join(decision.reasons))
            return
        if not self.ipsw_path:
            QMessageBox.warning(self, tr("警告"), tr("请先导入本地 IPSW。"))
            return
        self.plan = self.engine.build_plan(
            self.device, self.selected_firmware, self.ipsw_path,
            self.mode_combo.currentData(), self.verified,
        )
        self._render_plan()
        self._update_gates()

    def _start_flash(self) -> None:
        self._flash(self.engine.execute)

    def _retry_flash(self) -> None:
        self._flash(self.engine.rescue_retry)

    def _flash(self, function) -> None:
        if self.plan is None:
            return
        if not self.guard.confirm_flash(self.plan.firmware.version, self.plan.mode):
            return
        if self.plan.mode == MODE_ERASE and not self.guard.confirm_erase(self.plan.firmware.version):
            return
        self.progress.setValue(5)
        self.flash_output.clear()
        self._run(function, self.plan, on_line=self._on_flash_line,
                  on_success=self._on_flash_done, task_title=tr("正在刷机"))

    def _on_flash_line(self, line: str) -> None:
        self.flash_output.appendPlainText(line)
        phase = self.engine.phase_from_line(line)
        if phase:
            value = min(self.progress.value() + 20, 95)
            self.progress.setValue(value)
            self.home.set_task(tr("正在刷机"), phase, value)

    def _on_flash_done(self, result) -> None:
        if result.ok:
            self.progress.setValue(100)
            self.flash_output.appendPlainText(tr("刷机完成，设备正在重启。"))
        else:
            self.progress.setValue(0)
            self.flash_output.appendPlainText(tr("刷机失败，请导出诊断日志并查看「常见报错解决」。"))
            self.flash_output.appendPlainText(explain_error(result.output))

    # ---------- 门控 ----------

    def _update_gates(self) -> None:
        if not hasattr(self, "start_button"):
            return
        has_device = bool(self.device.mode)
        has_firmware = self.selected_firmware is not None and self.ipsw_path is not None
        backup_ok = self.backup_done or self.backup_ack.isChecked()
        battery_ok = self.device.battery is not None and self.device.battery >= 20 \
            or self.battery_ack.isChecked()
        ready = has_device and has_firmware and self.verified and backup_ok and battery_ok \
            and self.selected_firmware is not None and self.selected_firmware.signed
        self.build_plan_button.setEnabled(ready)
        self.start_button.setEnabled(ready and self.plan is not None)
        self.retry_button.setEnabled(self.plan is not None)
        self.download_button.setEnabled(self.selected_firmware is not None)
        self.verify_button.setEnabled(self.ipsw_path is not None)
        self.backup_now_button.setEnabled(bool(self.device.udid))
