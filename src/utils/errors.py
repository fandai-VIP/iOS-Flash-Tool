"""常见错误码解析：把 libimobiledevice / idevicerestore 的输出解释成可操作建议。"""

from __future__ import annotations

import re
from typing import List, Tuple

from .i18n import tr

# (正则, 中文说明键)
_RULES: List[Tuple[str, str]] = [
    (r"not signed|signature|tss", "签名验证失败：苹果已停止签名该版本，或 TSS 请求被拒绝。请重新查询可刷版本。"),
    (r"device not found|no device|could not connect", "设备未找到：检查数据线、USB 口与 Apple Mobile Device Service。"),
    (r"recovery|dfu", "设备停留在恢复/DFU 模式：按 DFU 指南重新进入模式后再刷，或点「退出恢复模式」。"),
    (r"permission|access denied|administrator", "权限不足：请以管理员身份运行本工具，并检查驱动权限。"),
    (r"sha1|checksum|mismatch|corrupt", "固件校验失败：重新从 Apple 官方 CDN 下载 IPSW，勿使用修改过的固件。"),
    (r"battery|low power", "电量不足：充电至 20% 以上再刷机。"),
    (r"baseband|nor", "基带写入失败：保持网络畅通，重新刷机；连续失败请提交诊断日志。"),
    (r"usb|connection|disconnect", "USB 连接中断：更换数据线并使用主板后置 USB 口，避免使用 USB Hub。"),
    (r"backup|encrypted", "备份失败：设备可能未解锁或未信任此电脑；若备份加密，请先输入备份密码。"),
    (r"activation|icloud", "涉及激活锁：本工具不提供绕过激活锁功能，请使用 Apple 官方渠道处理。"),
]


def explain_error(output: str) -> str:
    """返回最匹配的一条中文（或英文）解决方案。"""
    text = output or ""
    for pattern, message in _RULES:
        if re.search(pattern, text, re.IGNORECASE):
            return tr(message)
    return tr("未找到匹配的解决方案，请提交 Issue。")
