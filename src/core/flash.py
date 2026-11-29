"""刷机引擎：对 idevicerestore 做薄封装，所有阶段日志回传界面。

idevicerestore 默认执行保资料更新；传入 --erase 才会清空设备。
本模块绝不修改 IPSW、绝不绕过 Apple 签名机制。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from ..utils import paths
from ..utils.i18n import tr
from ..utils.logger import get_logger
from .backup import BackupManager
from .command import CommandResult, CommandRunner
from .device import DeviceInfo
from .firmware import FirmwareInfo
from .safety import MODE_ERASE, MODE_PRESERVE, SafetyGuard

log = get_logger("flash")

LineCallback = Callable[[str], None]


class SafetyError(RuntimeError):
    """安全门控未通过时抛出，禁止继续刷机。"""


@dataclass
class FlashPlan:
    """一次刷机任务的不可变快照。"""

    device: DeviceInfo
    firmware: FirmwareInfo
    ipsw_path: Path
    mode: str
    verified: bool


class FlashEngine:
    """负责构建计划并执行 idevicerestore。"""

    def __init__(
        self,
        guard: SafetyGuard,
        config: object,
        backup_manager: Optional[BackupManager] = None,
        runner: Optional[CommandRunner] = None,
    ) -> None:
        self.guard = guard
        self.config = config
        self.backups = backup_manager or BackupManager()
        self.runner = runner or CommandRunner(timeout=3600)
        self.tool = paths.tool_path("idevicerestore")

    @staticmethod
    def phase_from_line(line: str) -> Optional[str]:
        """把 idevicerestore 的输出映射为界面阶段。"""
        text = line.lower()
        if re.search(r"extract|unzip", text):
            return tr("解压固件")
        if re.search(r"verif|tss|signature", text):
            return tr("验证固件")
        if re.search(r"restore|flash|writing|baseband", text):
            return tr("写入设备")
        if re.search(r"reboot|restart|done", text):
            return tr("设备重启")
        return None

    def build_plan(
        self,
        device: DeviceInfo,
        firmware: FirmwareInfo,
        ipsw_path: Path,
        mode: str,
        verified: bool,
    ) -> FlashPlan:
        return FlashPlan(
            device=device,
            firmware=firmware,
            ipsw_path=Path(ipsw_path),
            mode=mode,
            verified=verified,
        )

    def execute(self, plan: FlashPlan, on_line: Optional[LineCallback] = None) -> CommandResult:
        """执行刷机；内部再次校验安全红线，防止调用方绕过。"""
        if not plan.firmware.signed:
            raise SafetyError(tr("该版本已停止签名，禁止刷机。"))
        if not plan.verified:
            raise SafetyError(tr("固件 SHA1 与官方不一致，禁止刷机。"))
        if plan.mode not in (MODE_PRESERVE, MODE_ERASE):
            raise SafetyError(tr("刷机模式无效。"))
        if not Path(plan.ipsw_path).is_file():
            raise FileNotFoundError(str(plan.ipsw_path))
        if not Path(self.tool).is_file():
            raise FileNotFoundError("idevicerestore")

        args = [self.tool, "--no-prompt", "--debug"]
        if plan.device.udid:
            args.extend(["--udid", plan.device.udid])
        if plan.mode == MODE_ERASE:
            args.append("--erase")
        args.append(str(plan.ipsw_path))

        log.info("flash plan: mode=%s firmware=%s", plan.mode, plan.firmware.version)

        def bridge(line: str) -> None:
            phase = self.phase_from_line(line)
            log.info("[idevicerestore] %s", line)
            if phase:
                log.info("PHASE: %s", phase)
            if on_line:
                on_line(line)

        return self.runner.stream(args, bridge)

    def rescue_retry(self, plan: FlashPlan, on_line: Optional[LineCallback] = None) -> CommandResult:
        """失败后设备通常停留在恢复模式，可直接用同一计划重刷。"""
        log.warning("rescue retry with same signed firmware")
        return self.execute(plan, on_line)
