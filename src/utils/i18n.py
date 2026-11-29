"""轻量双语翻译中枢：以中文原文作键，默认简体中文，可切换英文。

设计原则：
- 中文原文即键，新增文案时无需另造资源 ID；
- 未收录的键原样返回，界面不会出现空白；
- 语言偏好由调用方写入 Config，模块本身不依赖配置文件，避免循环导入。
"""

from __future__ import annotations

from typing import Any

LANG_ZH = "zh-CN"
LANG_EN = "en-US"
_language = LANG_ZH

TRANSLATIONS: dict[str, str] = {
    # 通用
    "确认": "Confirm",
    "取消": "Cancel",
    "关闭": "Close",
    "未知": "Unknown",
    "是": "Yes",
    "否": "No",
    "重试": "Retry",
    "刷新": "Refresh",
    "检测": "Detect",
    "开始": "Start",
    "完成": "Done",
    "失败": "Failed",
    "成功": "Success",
    "警告": "Warning",
    "错误": "Error",
    "提示": "Notice",
    "说明": "Details",
    "备注": "Notes",
    "大小": "Size",
    "版本": "Version",
    "构建号": "Build",
    "状态": "State",
    "机型": "Model",
    "代号": "Codename",
    "序列号": "Serial",
    "已签名": "Signed",
    "未签名": "Unsigned",
    "官方固件": "Official IPSW",
    "仅苹果官方固件": "Official Apple IPSW only",
    # 窗口与标签
    "iOS Flash Tool（iOS 刷机工具）": "iOS Flash Tool",
    "设备与驱动": "Device & Drivers",
    "固件与签名": "Firmware & Signing",
    "备份管理": "Backup",
    "刷机": "Flash",
    "DFU 指南": "DFU Guide",
    "日志": "Log",
    "工作模式：": "Flash mode:",
    "语言：": "Language:",
    "保资料升级": "Preserve Data Update",
    "完整刷机（清空设备）": "Full Restore (Erase)",
    "重新检测设备": "Rescan Device",
    "中文": "中文",
    "English": "English",
    # 免责声明
    "免责声明": "Disclaimer",
    "刷机有风险，操作需谨慎，仅作技术交流使用。":
        "Flashing is risky. Proceed with caution. For technical exchange only.",
    "⚠ 免责声明：刷机有风险！本工具仅使用苹果官方 IPSW，不提供越狱、绕 ID、破解激活等违规功能。":
        "⚠ Disclaimer: flashing is risky! This tool uses official Apple IPSW only and provides no jailbreak, iCloud bypass, or activation unlock.",
    "刷机有风险，操作不当可能导致设备变砖或数据永久丢失。\n\n"
    "本软件仅用于技术交流，作者不对任何设备损坏或数据丢失承担责任。\n"
    "使用前请完整阅读 docs/免责声明.md，并自行备份重要数据。":
        "Flashing is risky. Improper operation may brick the device or permanently lose data.\n\n"
        "This software is for technical exchange only. The author is not liable for device damage or data loss.\n"
        "Read docs/免责声明_EN.md fully and back up important data before use.",
    "刷机有风险，操作不当可能导致设备变砖或数据永久丢失。":
        "Flashing is risky. Improper operation may brick the device or permanently lose data.",
    # 设备
    "未连接": "Not connected",
    "正常模式": "Normal mode",
    "恢复模式": "Recovery mode",
    "DFU 模式": "DFU mode",
    "设备状态": "Device Status",
    "iOS 版本": "iOS Version",
    "ECID": "ECID",
    "激活状态": "Activation",
    "电量": "Battery",
    "无法读取电量，请自行确认电量充足。":
        "Battery level unavailable. Please confirm the device is sufficiently charged.",
    "电量不足：当前 %s%%，请先充电后再刷机。":
        "Low battery: %s%%. Charge the device before flashing.",
    "检测并修复驱动": "Detect & Repair Drivers",
    "Apple Mobile Device Service 未运行，请先安装 iTunes 或 Apple 设备驱动。":
        "Apple Mobile Device Service is not running. Install iTunes or the Apple device driver first.",
    "Apple Mobile Device Service 正常。": "Apple Mobile Device Service is running.",
    "驱动说明已在新窗口打开。": "Driver guide opened in your browser.",
    "未检测到设备。请确认数据线、USB 端口与驱动。":
        "No device detected. Check the cable, USB port, and driver.",
    "已进入恢复模式。": "Device is now in Recovery mode.",
    "已退出恢复模式。": "Device has left Recovery mode.",
    "进入恢复模式": "Enter Recovery",
    "退出恢复模式": "Exit Recovery",
    # 固件
    "当前可刷官方版本": "Currently Signed Official Versions",
    "查询签名状态": "Query Signing Status",
    "导入本地 IPSW": "Import Local IPSW",
    "下载所选固件": "Download Selected IPSW",
    "校验本地固件": "Verify Local IPSW",
    "固件校验": "Firmware Verification",
    "固件来源": "Source",
    "Apple 官方 CDN": "Apple Official CDN",
    "本地文件": "Local file",
    "签名校验通过，固件与苹果官方 SHA1 一致。":
        "Signature check passed; IPSW SHA1 matches Apple's official value.",
    "固件 SHA1 与官方不一致，禁止刷机。":
        "IPSW SHA1 does not match the official value. Flashing is disabled.",
    "该版本已停止签名，禁止刷机。":
        "This version is no longer signed. Flashing is disabled.",
    "仅 Apple 官方 IPSW 被接受，禁止修改固件或自定义固件。":
        "Only official Apple IPSW files are accepted. Modified or custom firmware is forbidden.",
    "固件下载完成：%s": "Firmware downloaded: %s",
    "正在下载：%s": "Downloading: %s",
    # 备份
    "一键整机备份": "Full Device Backup",
    "备份目录": "Backup Folder",
    "校验备份": "Verify Backup",
    "还原备份": "Restore Backup",
    "选择性导出": "Selective Export",
    "备份前请确认设备已解锁并信任此电脑。":
        "Before backup, unlock the device and trust this computer.",
    "备份完成：%s": "Backup completed: %s",
    "备份已通过完整性校验。": "Backup passed integrity verification.",
    "备份完整性校验失败。": "Backup integrity verification failed.",
    "idevicebackup2 不支持选择性还原到设备；本工具提供选择性导出，文件需由用户自行决定如何处理。":
        "idevicebackup2 does not support selective restore to a device. This tool offers selective export; how to use the files is up to you.",
    "导出所选文件": "Export Selected Files",
    # 刷机
    "刷机计划": "Flash Plan",
    "生成刷机计划": "Build Flash Plan",
    "开始刷机": "Start Flash",
    "重新刷机（救砖）": "Retry Flash (Rescue)",
    "刷机过程中请勿断开 USB 或关闭程序。":
        "Do not disconnect USB or close the program while flashing.",
    "所有刷机操作必须二次确认。": "Every flash operation requires secondary confirmation.",
    "⚠ 完整刷机会永久清空设备上的所有数据，且不可撤销！":
        "⚠ A full restore permanently erases all data on the device and cannot be undone!",
    "请输入「%s」以继续：": "Type '%s' to continue:",
    "清空设备": "ERASE DEVICE",
    "ERASE DEVICE": "ERASE DEVICE",
    "保资料升级不承诺 100% 保留数据，刷机前必须先备份。":
        "Preserve-data updates do not guarantee 100% data retention. Back up before flashing.",
    "刷机失败后设备通常停留在恢复模式，可直接重刷救砖，不会因此变砖。":
        "After a failed flash the device usually stays in Recovery mode and can be re-flashed; this alone does not brick it.",
    "刷机完成，设备正在重启。": "Flash finished; the device is restarting.",
    "刷机失败，请导出诊断日志并查看「常见报错解决」。":
        "Flash failed. Export diagnostics and check the FAQ.",
    "解压固件": "Extracting firmware",
    "验证固件": "Verifying firmware",
    "写入设备": "Writing to device",
    "设备重启": "Device reboot",
    "准备中": "Preparing",
    # DFU
    "DFU 模式分步引导": "DFU Mode Step-by-Step Guide",
    "选择设备系列": "Select device family",
    "iPhone 8 及更新机型": "iPhone 8 and newer",
    "iPhone 7 / 7 Plus": "iPhone 7 / 7 Plus",
    "iPhone 6s 及更早机型": "iPhone 6s and earlier",
    "DFU 进入步骤会随机型变化，请严格按图示操作。":
        "DFU entry steps vary by model. Follow the guide exactly.",
    # 日志与错误
    "导出诊断包": "Export Diagnostics",
    "运行日志会显示在这里。": "Runtime logs appear here.",
    "崩溃诊断报告已生成：%s": "Crash diagnostic report generated: %s",
    "错误解析：": "Error analysis:",
    "未找到匹配的解决方案，请提交 Issue。": "No matching solution found. Please file an Issue.",
    "未找到 bin/idevicerestore.exe，请阅读 bin/README.md。":
        "bin/idevicerestore.exe not found. Read bin/README.md.",
    "签名查询失败：%s": "Signing query failed: %s",
    "下载失败：%s": "Download failed: %s",
    "校验失败：%s": "Verification failed: %s",
    "刷机失败：%s": "Flash failed: %s",
    "驱动检测失败：%s": "Driver detection failed: %s",
    "查询签名状态失败": "Signing query failed",
    "下载固件失败": "Firmware download failed",
    "导入固件失败": "Firmware import failed",
    "备份失败": "Backup failed",
    "还原失败": "Restore failed",
    "刷机被安全门控拦截：": "Flash blocked by safety gate:",
    "刷机模式无效。": "Invalid flash mode.",
    "刷机确认": "Flash Confirmation",
    "确认执行": "CONFIRM",
    "固件校验失败：重新从 Apple 官方 CDN 下载 IPSW，勿使用修改过的固件。":
        "Firmware verification failed: re-download the IPSW from Apple's official CDN. Never use modified firmware.",
    "未在可刷版本中找到该固件，或 SHA1 与官方不一致。":
        "This firmware was not found among signed versions, or its SHA1 does not match the official value.",
    "请先导入本地 IPSW。": "Import a local IPSW first.",
    "日志系统已初始化": "Logging initialized",
    "生成时间": "Generated at",
    "工具": "Tools",
    "中文": "Chinese",
    "iOS Flash Tool 诊断包。提交 Issue 前请检查并删除隐私信息。\n":
        "iOS Flash Tool diagnostics. Review and remove private information before filing an Issue.\n",
    "签名验证失败：苹果已停止签名该版本，或 TSS 请求被拒绝。请重新查询可刷版本。":
        "Signature verification failed: Apple no longer signs this version, or the TSS request was rejected. Re-query signed versions.",
    "设备未找到：检查数据线、USB 口与 Apple Mobile Device Service。":
        "Device not found: check the cable, USB port, and Apple Mobile Device Service.",
    "设备停留在恢复/DFU 模式：按 DFU 指南重新进入模式后再刷，或点「退出恢复模式」。":
        "Device is stuck in Recovery/DFU mode: follow the DFU guide to re-enter a mode, or click Exit Recovery.",
    "权限不足：请以管理员身份运行本工具，并检查驱动权限。":
        "Insufficient privileges: run this tool as Administrator and check driver permissions.",
    "电量不足：充电至 20% 以上再刷机。":
        "Low battery: charge to at least 20% before flashing.",
    "基带写入失败：保持网络畅通，重新刷机；连续失败请提交诊断日志。":
        "Baseband write failed: stay online and re-flash. If it keeps failing, export diagnostics.",
    "USB 连接中断：更换数据线并使用主板后置 USB 口，避免使用 USB Hub。":
        "USB connection lost: try another cable and a rear motherboard USB port; avoid hubs.",
    "备份失败：设备可能未解锁或未信任此电脑；若备份加密，请先输入备份密码。":
        "Backup failed: unlock the device and trust this computer; enter the backup password if encrypted.",
    "涉及激活锁：本工具不提供绕过激活锁功能，请使用 Apple 官方渠道处理。":
        "Activation lock detected: this tool does not bypass activation locks. Use Apple official channels.",

    # iOS 主屏风格
    "主屏幕": "Home Screen",
    "主屏": "Home",
    "时钟": "Clock",
    "系统状态": "System Status",
    "快捷控制": "Quick Controls",
    "检测": "Detect",
    "检测设备": "Detect Device",
    "驱动": "Drivers",
    "设备": "Device",
    "固件": "Firmware",
    "备份": "Backup",
    "救砖": "Rescue",
    "DFU 指南": "DFU Guide",
    "向导": "Wizard",
    "iOS 官方固件模式": "iOS Official IPSW Mode",
    "未检测到设备": "No device detected",
    "Apple 签名状态": "Apple signing status",
    "SHA1 校验": "SHA1 verification",
    "iOS 版本代际": "iOS version generation",
    "一键刷机": "One-Tap Flash",
    "一键刷机完成": "One-tap flash complete",
    "一键刷机完成，设备正在重启。": "One-tap flash complete. The device is restarting.",
    "一键流程会自动完成：检测设备 → 查询官方签名 → 下载 IPSW → SHA1 校验 → 备份 → 刷机。仅使用 Apple 官方固件，不会绕过签名或激活锁。": "The one-tap flow automatically detects the device, checks signing status, downloads the IPSW, verifies SHA1, creates a backup and flashes. Only official Apple firmware is used; signing or activation locks are never bypassed.",
    "下载固件": "Downloading firmware",
    "任务失败": "Task failed",
    "创建备份": "Creating backup",
    "刷入固件": "Flashing firmware",
    "刷机前自动备份（推荐）": "Automatic backup before flashing (recommended)",
    "即将自动检测设备并刷入 %s（%s），过程中请勿断开 USB。": "The device will be detected and flashed to %s (%s). Do not disconnect USB during the process.",
    "备份失败，已中止一键刷机。": "Backup failed. One-tap flash aborted.",
    "备份设备数据": "Backing up device data",
    "安全门控拦截：": "Blocked by safety guard: ",
    "导入固件": "Importing firmware",
    "就绪": "Ready",
    "工作模式": "Mode",
    "已连接设备": "Device connected",
    "开始一键刷机": "Start One-Tap Flash",
    "当前签名版本中没有 iOS %s，请改选其他代际。": "No signed iOS %s is available. Please choose another generation.",
    "我已确认电量充足": "I confirm the battery is sufficiently charged",
    "所选代际与实际机型不一致，按实际机型继续": "Selected generation does not match the detected model; continuing with the actual model",
    "未检测到设备，请连接设备并信任此电脑。": "No device detected. Connect the device and trust this computer.",
    "查询签名": "Checking signing status",
    "校验固件": "Verifying firmware",
    "正在刷机": "Flashing",
    "等待任务": "Waiting for task",
    "设备代际": "Device generation",
    "设备正在重启": "Device is restarting",
    "该机型暂无可刷的官方签名固件。": "No signed official firmware is available for this model.",
    "读取设备信息": "Reading device information",
    "阶段进度": "Stage progress",
    "驱动检测": "Driver check",
    "Apple 当前未签名 iOS %s；当前签名：%s。": "Apple is not signing iOS %s; currently signed: %s.",
    "Apple 当前未签名该机型的任何系统版本。": "Apple is not signing any firmware version for this model.",
    "iOS / iPadOS 版本": "iOS / iPadOS version",
    "iPadOS 官方固件模式": "Official iPadOS firmware mode",
    "从 iOS 1 到最新版（含 iPadOS）选择目标系统。工具会按设备型号、当前系统与 Apple 签名状态判断是否可刷；仅使用 Apple 官方 IPSW，不绕过签名或激活锁。": "Choose a target from iOS 1 to the latest release (including iPadOS). The tool checks the model, installed version and Apple signing status before flashing. Only official Apple IPSW files are used; signing and activation locks are never bypassed.",
    "兼容性提示": "Compatibility note",
    "兼容性：": "Compatibility: ",
    "已识别为 iPad，将使用 Apple 官方 iPadOS IPSW 刷机。": "iPad detected. An official Apple iPadOS IPSW will be used.",
    "已识别为 iPad，将使用官方 iPadOS IPSW": "iPad detected; using official iPadOS IPSW",
    "无法读取 ProductType，无法判断代际，请先用「检测」读取设备信息。": "ProductType unavailable; generation cannot be determined. Run detection first.",
    "未检测到设备，请先连接设备并信任此电脑。": "No device detected. Connect it and trust this computer.",
    "未知的目标版本，请重新选择。": "Unknown target version. Please select again.",
    "电量低于 20%，请先充电后再刷机。": "Battery below 20%. Charge before flashing.",
    "等待设备检测结果": "Waiting for device detection",
    "设备不兼容：": "Device incompatible: ",
    "设备处于 DFU / 恢复模式，无法读取当前系统版本。": "Device is in DFU / recovery mode; the installed version cannot be read.",
    "该机型出厂系统为 iOS %s，无法刷入更低版本。": "This model shipped with iOS %s and cannot run an older version.",
    "跨大版本升级，请先完成整机备份。": "Upgrading across major versions. Complete a full backup first.",
    "iPad（带 Home 键）/ 老款 iPad mini": "iPad with Home button / older iPad mini",
    "iPad Pro / iPad Air / 新款 iPad mini（无 Home 键）": "iPad Pro / iPad Air / newer iPad mini (no Home button)",
    "1. 用 USB 将 iPad 连接到电脑，先关闭设备。": "1. Connect the iPad to the computer with USB, then power it off.",
    "2. 长按 Home 键，保持按住的同时将 iPad 连接到电脑。": "2. Hold the Home button and keep holding it while connecting the iPad to the computer.",
    "3. 继续按住 Home 键约 10 秒，直到工具识别到 DFU 模式。": "3. Keep holding Home for about 10 seconds until the tool detects DFU mode.",
    "4. 屏幕应保持全黑；若出现 Apple Logo 或恢复模式图标，请重新操作。": "4. The screen must stay black. If the Apple logo or recovery screen appears, start over.",
    "1. 关闭 iPad，并确认已连接 USB 数据线。": "1. Power off the iPad and make sure the USB cable is connected.",
    "2. 长按顶部按钮 10 秒。": "2. Hold the top button for 10 seconds.",
    "3. 保持按住顶部按钮，同时按住音量减按钮 5 秒。": "3. While still holding the top button, hold the volume down button for 5 seconds.",
    "4. 松开音量减按钮，继续按住顶部按钮直到工具识别到 DFU 模式。": "4. Release volume down and keep holding the top button until the tool detects DFU mode.",
    "5. 屏幕应保持全黑；若出现 Apple Logo，请重新操作。": "5. The screen must stay black. If the Apple logo appears, start over.",
}


def set_language(language: str) -> None:
    global _language
    _language = language if language in (LANG_ZH, LANG_EN) else LANG_ZH


def get_language() -> str:
    return _language


def load_from_config(config: Any) -> None:
    """从配置对象读取语言偏好；未设置时保持中文默认。"""
    set_language(config.get("language", LANG_ZH))


def save_to_config(config: Any) -> None:
    config.set("language", _language)
    config.save()


def tr(text: str) -> str:
    """翻译用户可见文案；英文模式下未收录的中文原样返回。"""
    if _language == LANG_ZH:
        return text
    return TRANSLATIONS.get(text, text)
