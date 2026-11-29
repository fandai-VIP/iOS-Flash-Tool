"""安全门控：所有危险操作必须经过此处，禁止界面层绕过。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional

from ..utils.i18n import tr
from .device import DeviceInfo, MODE_DFU, MODE_NORMAL, MODE_RECOVERY
from .firmware import FirmwareInfo

ConfirmCallback = Callable[[str, str, str], bool]

MODE_PRESERVE = "preserve"
MODE_ERASE = "erase"


@dataclass
class SafetyDecision:
    allowed: bool
    reasons: List[str] = field(default_factory=list)


def erase_token() -> str:
    """完整刷机必须手动输入的确认文字，随界面语言变化。"""
    return tr("清空设备")


class SafetyGuard:
    """集中管理二次确认与不可突破的红线。"""

    def __init__(self, config: Any, confirmer: Optional[ConfirmCallback] = None) -> None:
        self.config = config
        self.confirmer = confirmer

    def confirm(self, title: str, message: str, expected: str = "") -> bool:
        """无确认器时一律拒绝，绝不静默放行。"""
        if self.confirmer is None:
            return False
        return bool(self.confirmer(title, message, expected))

    def preflight(
        self,
        device: DeviceInfo,
        firmware: Optional[FirmwareInfo],
        verified: bool,
        mode: str,
        backup_done: bool,
        battery_ack: bool,
    ) -> SafetyDecision:
        """刷机前检查；任一红线触发即禁止刷机。"""
        reasons: List[str] = []

        if device.mode not in (MODE_NORMAL, MODE_RECOVERY, MODE_DFU):
            reasons.append(tr("未检测到设备。请确认数据线、USB 端口与驱动。"))

        if firmware is None:
            reasons.append(tr("仅 Apple 官方 IPSW 被接受，禁止修改固件或自定义固件。"))
        else:
            if not firmware.signed:
                reasons.append(tr("该版本已停止签名，禁止刷机。"))
            if not verified:
                reasons.append(tr("固件 SHA1 与官方不一致，禁止刷机。"))

        if not verified:
            reasons.append(tr("固件校验失败：重新从 Apple 官方 CDN 下载 IPSW，勿使用修改过的固件。"))

        if device.battery is not None and device.battery < 20:
            reasons.append(tr("电量不足：当前 %s%%，请先充电后再刷机。") % device.battery)
        elif device.battery is None and not battery_ack:
            reasons.append(tr("无法读取电量，请自行确认电量充足。"))

        if mode == MODE_PRESERVE and not backup_done:
            reasons.append(tr("保资料升级不承诺 100% 保留数据，刷机前必须先备份。"))

        if mode not in (MODE_PRESERVE, MODE_ERASE):
            reasons.append(tr("刷机模式无效。"))

        return SafetyDecision(allowed=not reasons, reasons=reasons)

    def confirm_flash(self, target: str, mode: str) -> bool:
        """每一次刷机都必须单独确认。"""
        message = (
            f"{tr('刷机')}: {target}\n"
            f"{tr('工作模式：')} {tr('保资料升级') if mode == MODE_PRESERVE else tr('完整刷机（清空设备）')}\n\n"
            + tr("所有刷机操作必须二次确认。")
            + "\n"
            + tr("刷机过程中请勿断开 USB 或关闭程序。")
        )
        return self.confirm(tr("刷机确认"), message, "")

    def confirm_erase(self, target: str) -> bool:
        """完整刷机额外要求手动输入确认文字。"""
        token = erase_token()
        message = (
            f"{tr('⚠ 完整刷机会永久清空设备上的所有数据，且不可撤销！')}\n\n"
            f"{target}\n\n"
            f"{tr('请输入「%s」以继续：') % token}"
        )
        return self.confirm(tr("免责声明"), message, token)
