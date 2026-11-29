"""设备识别：基于 idevice_id / ideviceinfo / irecovery 的只读检测。"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from ..utils import paths
from ..utils.i18n import tr
from ..utils.logger import get_logger
from .command import CommandResult, CommandRunner

log = get_logger("device")

MODE_NORMAL = "normal"
MODE_RECOVERY = "recovery"
MODE_DFU = "dfu"
MODE_UNKNOWN = "unknown"

_MODEL_NAMES = {
    # iPhone
    "iPhone9,1": "iPhone 7",
    "iPhone9,3": "iPhone 7 Plus",
    "iPhone10,1": "iPhone 8",
    "iPhone10,2": "iPhone 8 Plus",
    "iPhone10,3": "iPhone X",
    "iPhone11,2": "iPhone XS",
    "iPhone11,4": "iPhone XS Max",
    "iPhone11,8": "iPhone XR",
    "iPhone12,1": "iPhone 11",
    "iPhone12,3": "iPhone 11 Pro",
    "iPhone12,5": "iPhone 11 Pro Max",
    "iPhone13,1": "iPhone 12 mini",
    "iPhone13,2": "iPhone 12",
    "iPhone13,3": "iPhone 12 Pro",
    "iPhone14,2": "iPhone 13 Pro",
    "iPhone14,3": "iPhone 13 Pro Max",
    "iPhone14,5": "iPhone 13",
    "iPhone15,2": "iPhone 14 Pro",
    "iPhone15,3": "iPhone 14 Pro Max",
    "iPhone16,1": "iPhone 15 Pro",
    "iPhone16,2": "iPhone 15 Pro Max",
    "iPhone17,1": "iPhone 16 Pro",
    "iPhone18,1": "iPhone 17 Pro",
    # iPad / iPadOS
    "iPad2,1": "iPad 2",
    "iPad3,1": "iPad (第 3 代)",
    "iPad4,1": "iPad Air",
    "iPad5,3": "iPad Air 2",
    "iPad6,3": "iPad Pro 9.7 英寸",
    "iPad6,7": "iPad Pro 12.9 英寸",
    "iPad6,11": "iPad (第 5 代)",
    "iPad7,1": "iPad Pro 12.9 英寸 (第 2 代)",
    "iPad7,3": "iPad Pro 10.5 英寸",
    "iPad7,5": "iPad (第 6 代)",
    "iPad8,1": "iPad Pro 11 英寸",
    "iPad8,5": "iPad Pro 12.9 英寸 (第 3 代)",
    "iPad11,1": "iPad mini (第 5 代)",
    "iPad11,3": "iPad Air (第 3 代)",
    "iPad11,6": "iPad (第 8 代)",
    "iPad12,1": "iPad (第 9 代)",
    "iPad13,1": "iPad Air (第 4 代)",
    "iPad13,4": "iPad Pro 11 英寸 (第 3 代)",
    "iPad13,8": "iPad Pro 12.9 英寸 (第 5 代)",
    "iPad14,1": "iPad mini (第 6 代)",
    "iPad14,3": "iPad Pro 11 英寸 (第 4 代)",
    "iPad14,5": "iPad Pro 12.9 英寸 (第 6 代)",
    "iPad15,3": "iPad Air (第 7 代)",
    "iPad16,3": "iPad Pro 11 英寸 (第 5 代)",
}


def is_ipad(identifier: str) -> bool:
    """ProductType 是否为 iPad（iPadOS 与 iOS 共用官方 IPSW 通道）。"""
    return (identifier or "").lower().startswith("ipad")


@dataclass
class DeviceInfo:
    """一次检测得到的设备快照。"""

    udid: str = ""
    mode: str = MODE_UNKNOWN
    product_type: str = ""
    model_name: str = ""
    ios_version: str = ""
    ecid: str = ""
    serial: str = ""
    activation: str = ""
    battery: Optional[int] = None
    extra: Dict[str, str] = field(default_factory=dict)

    def summary(self) -> str:
        lines = [
            f"{tr('状态')}: {mode_text(self.mode)}",
            f"{tr('机型')}: {self.model_name or self.product_type or tr('未知')}",
            f"{tr('代号')}: {self.product_type or tr('未知')}",
            f"{tr('iOS 版本')}: {self.ios_version or tr('未知')}",
            f"ECID: {self.ecid or tr('未知')}",
            f"{tr('序列号')}: {self.serial or tr('未知')}",
            f"{tr('激活状态')}: {self.activation or tr('未知')}",
        ]
        if self.battery is None:
            lines.append(f"{tr('电量')}: {tr('未知')} ({tr('无法读取电量，请自行确认电量充足。')})")
        else:
            lines.append(f"{tr('电量')}: {self.battery}%")
        return "\n".join(lines)


def mode_text(mode: str) -> str:
    """模式显示名，按当前语言动态翻译。"""
    return {
        MODE_NORMAL: tr("正常模式"),
        MODE_RECOVERY: tr("恢复模式"),
        MODE_DFU: tr("DFU 模式"),
        MODE_UNKNOWN: tr("未连接"),
    }.get(mode, mode)


def model_name(identifier: str) -> str:
    return _MODEL_NAMES.get(identifier, identifier)


def _parse_key_values(output: str) -> Dict[str, str]:
    """解析 `key: value` 风格的命令输出。"""
    result: Dict[str, str] = {}
    for line in output.splitlines():
        match = re.match(r"^\s*([A-Za-z0-9_ .-]+)\s*:\s*(.*)$", line)
        if match:
            result[match.group(1).strip()] = match.group(2).strip()
    return result


class DeviceDetector:
    """只读设备检测器，不执行任何擦除或写入。"""

    def __init__(self, runner: Optional[CommandRunner] = None) -> None:
        self.runner = runner or CommandRunner()
        self.idevice_id = paths.tool_path("idevice_id")
        self.ideviceinfo = paths.tool_path("ideviceinfo")
        self.irecovery = paths.tool_path("irecovery")

    def tools_ready(self) -> bool:
        return all(Path(tool).is_file() for tool in (self.idevice_id, self.ideviceinfo, self.irecovery))

    def list_devices(self) -> List[str]:
        if not Path(self.idevice_id).is_file():
            return []
        result = self.runner.run([self.idevice_id, "-l"])
        if not result.ok:
            return []
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]

    def _read_info(self, udid: str) -> Dict[str, str]:
        if not Path(self.ideviceinfo).is_file():
            return {}
        result = self.runner.run([self.ideviceinfo, "-u", udid])
        return _parse_key_values(result.stdout) if result.ok else {}

    def _read_battery(self, udid: str) -> Optional[int]:
        if not Path(self.ideviceinfo).is_file():
            return None
        for domain in ("com.apple.mobile.battery", None):
            args = [self.ideviceinfo, "-u", udid]
            if domain:
                args.extend(["-q", domain])
            result = self.runner.run(args, timeout=30)
            data = _parse_key_values(result.stdout)
            for key in ("BatteryLevel", "BatteryCurrentCapacity", "BatteryLevelPercent"):
                if key in data:
                    try:
                        return int(float(data[key]))
                    except ValueError:
                        continue
        return None

    def detect(self) -> DeviceInfo:
        """优先检测正常模式，其次用 irecovery 判断恢复/DFU。"""
        udids = self.list_devices()
        if udids:
            udid = udids[0]
            data = self._read_info(udid)
            return DeviceInfo(
                udid=udid,
                mode=MODE_NORMAL,
                product_type=data.get("ProductType", ""),
                model_name=model_name(data.get("ProductType", "")),
                ios_version=data.get("ProductVersion", ""),
                ecid=data.get("ECID", ""),
                serial=data.get("SerialNumber", ""),
                activation=data.get("ActivationState", ""),
                battery=self._read_battery(udid),
                extra=data,
            )

        if Path(self.irecovery).is_file():
            result = self.runner.run([self.irecovery, "-q"], timeout=30)
            if result.ok:
                data = _parse_key_values(result.stdout)
                state = (data.get("MODE") or data.get("State") or "").lower()
                mode = MODE_DFU if "dfu" in state else MODE_RECOVERY if state else MODE_UNKNOWN
                product = data.get("PRODUCT", data.get("ProductType", ""))
                return DeviceInfo(
                    mode=mode,
                    product_type=product,
                    model_name=model_name(product),
                    ecid=data.get("ECID", ""),
                    extra=data,
                )
        return DeviceInfo()

    def check_driver(self) -> bool:
        """检测 Apple Mobile Device Service；非 Windows 平台视为无需检测。"""
        if not sys.platform.startswith("win"):
            return True
        result = self.runner.run(["sc", "query", "Apple Mobile Device Service"], timeout=30)
        return result.ok and "RUNNING" in result.stdout.upper()

    def enter_recovery(self, udid: str) -> CommandResult:
        tool = paths.tool_path("ideviceenterrecovery")
        return self.runner.run([tool, udid], timeout=60)

    def exit_recovery(self) -> CommandResult:
        return self.runner.run([self.irecovery, "-n"], timeout=60)
