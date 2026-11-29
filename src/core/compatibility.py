"""iOS / iPadOS 版本目录与设备兼容性判定。

只读判断：根据设备 ProductType、当前系统版本、Apple 当前签名版本和电量，
判断用户选择的系统版本是否可刷。最终是否放行仍由 SafetyGuard 决定。
iPad 使用同一套官方 IPSW 通道，固件在 Apple 侧称为 iPadOS。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, List, Optional

from ..utils.i18n import LANG_EN, get_language, tr

# (数据值, 中文标签, 英文标签, 主版本号)
IOS_VERSIONS: tuple[tuple[str, str, str, int], ...] = (
    ("latest", "最新签名版本（自动）", "Latest signed (auto)", 0),
    ("27", "iOS / iPadOS 27", "iOS / iPadOS 27", 27),
    ("26", "iOS / iPadOS 26", "iOS / iPadOS 26", 26),
    ("18", "iOS / iPadOS 18", "iOS / iPadOS 18", 18),
    ("17", "iOS 17 / iPadOS 17", "iOS 17 / iPadOS 17", 17),
    ("16", "iOS 16 / iPadOS 16", "iOS 16 / iPadOS 16", 16),
    ("15", "iOS 15 / iPadOS 15", "iOS 15 / iPadOS 15", 15),
    ("14", "iOS 14 / iPadOS 14", "iOS 14 / iPadOS 14", 14),
    ("13", "iOS 13 / iPadOS 13", "iOS 13 / iPadOS 13", 13),
    ("12", "iOS 12", "iOS 12", 12),
    ("11", "iOS 11", "iOS 11", 11),
    ("10", "iOS 10", "iOS 10", 10),
    ("9", "iOS 9", "iOS 9", 9),
    ("8", "iOS 8", "iOS 8", 8),
    ("7", "iOS 7", "iOS 7", 7),
    ("6", "iOS 6", "iOS 6", 6),
    ("5", "iOS 5", "iOS 5", 5),
    ("4", "iOS 4", "iOS 4", 4),
    ("3", "iPhone OS 3", "iPhone OS 3", 3),
    ("2", "iPhone OS 2", "iPhone OS 2", 2),
    ("1", "iPhone OS 1", "iPhone OS 1", 1),
)

# ProductType 主序号 -> 出厂最低系统版本（经验值，最终以 Apple 签名状态为准）
_MIN_IOS = {
    "iphone": {
        1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9,
        10: 10, 11: 12, 12: 13, 13: 14, 14: 16, 15: 17, 16: 18,
        17: 26, 18: 27,
    },
    "ipad": {
        1: 3, 2: 4, 3: 5, 4: 6, 5: 6, 6: 9, 7: 11, 8: 13,
        9: 14, 10: 15, 11: 16, 12: 17, 13: 17, 14: 18, 15: 26, 16: 27,
    },
    "iphoneduo": {1: 27},
}


@dataclass
class CompatResult:
    ok: bool
    level: str                      # ok / warn / block
    blockers: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    summary: str = ""

    @property
    def text(self) -> str:
        parts = list(self.blockers) + list(self.warnings)
        return "；".join(parts) if parts else self.summary


def version_label(value: str) -> str:
    for item in IOS_VERSIONS:
        if item[0] == value:
            return item[2] if get_language() == LANG_EN else item[1]
    return value


def version_major(value: str) -> Optional[int]:
    for item in IOS_VERSIONS:
        if item[0] == value:
            return item[3] or None
    return None


def parse_major(version: str) -> Optional[int]:
    if not version:
        return None
    match = re.match(r"\s*(\d+)", str(version))
    if not match:
        return None
    number = int(match.group(1))
    # 19~25 被 Apple 跳过，历史版本号直接保留
    return number or None


def is_ipad(product_type: str) -> bool:
    return (product_type or "").lower().startswith("ipad")


def product_family(product_type: str) -> tuple[str, Optional[int]]:
    match = re.match(r"\s*([a-z]+)(\d+)", (product_type or "").lower())
    if not match:
        return "", None
    family = match.group(1)
    # iphone17,2 / ipad14,3 / iphoneduo1,1
    return family, int(match.group(2))


def minimum_ios(product_type: str) -> Optional[int]:
    family, generation = product_family(product_type)
    return _MIN_IOS.get(family, {}).get(generation) if generation else None


def check_device(device, target: str, signed_versions: Optional[Iterable[str]] = None) -> CompatResult:
    """根据设备快照与签名版本判断是否可刷目标系统。"""
    blockers: List[str] = []
    warnings: List[str] = []
    label = version_label(target)
    major = version_major(target)

    if major is None and target != "latest":
        blockers.append(tr("未知的目标版本，请重新选择。"))

    if not getattr(device, "mode", ""):
        blockers.append(tr("未检测到设备，请先连接设备并信任此电脑。"))

    product = getattr(device, "product_type", "") or ""
    if product:
        if is_ipad(product):
            warnings.append(tr("已识别为 iPad，将使用 Apple 官方 iPadOS IPSW 刷机。"))
        minimum = minimum_ios(product)
        if minimum and major and major < minimum:
            blockers.append(
                tr("该机型出厂系统为 iOS %s，无法刷入更低版本。") % minimum
            )
    else:
        warnings.append(tr("无法读取 ProductType，无法判断代际，请先用「检测」读取设备信息。"))

    signed = sorted({m for item in (signed_versions or []) if (m := parse_major(item))})
    if signed_versions is not None:
        if not signed:
            blockers.append(tr("Apple 当前未签名该机型的任何系统版本。"))
        elif major and major not in signed:
            blockers.append(
                tr("Apple 当前未签名 iOS %s；当前签名：%s。")
                % (major, ", ".join(str(v) for v in signed))
            )

    current_text = getattr(device, "ios_version", "") or ""
    current = parse_major(current_text)
    if current and major and major > current:
        warnings.append(tr("跨大版本升级，请先完成整机备份。"))

    battery = getattr(device, "battery", None)
    if battery is not None and battery < 20:
        blockers.append(tr("电量低于 20%，请先充电后再刷机。"))
    elif battery is None:
        warnings.append(tr("无法读取电量，请自行确认电量充足。"))

    if getattr(device, "mode", "") in ("dfu", "recovery"):
        warnings.append(tr("设备处于 DFU / 恢复模式，无法读取当前系统版本。"))

    current = current_text or tr("未知")
    if get_language() == LANG_EN:
        summary = f"Detected iOS {current} · target {label}"
        if product:
            summary += f" · {product}"
    else:
        summary = f"检测到 iOS {current} · 目标 {label}"
        if product:
            summary += f" · {product}"

    if blockers:
        level = "block"
    elif warnings:
        level = "warn"
    else:
        level = "ok"
    return CompatResult(
        ok=not blockers, level=level, blockers=blockers,
        warnings=warnings, summary=summary,
    )
