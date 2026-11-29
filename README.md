# iOS Flash Tool（iOS 刷机工具）

中文 | [English](README_EN.md)

> 📚 [快捷跳转目录 / Quick Navigation](INDEX.md) — 找不到主程序？点这里直达 `src/main.py` 和全部文档。

> 基于 `libimobiledevice` / `idevicerestore` 开源库封装的 Windows 桌面端 iOS 刷机工具。开源、无广告、无捆绑、稳定优先。

> ## ⚠️ 免责声明
>
> **刷机有风险，操作需谨慎，仅作技术交流使用！** 操作不当可能导致设备变砖、数据永久丢失或失去保修。
> 作者与贡献者不对任何设备损坏、数据丢失或由此产生的间接损失承担责任。
> 使用前请完整阅读 [免责声明](docs/免责声明.md)，并自行备份重要资料。

> ## ✅ 合规声明
>
> **本工具仅支持苹果官方 IPSW 固件，不提供越狱、绕 ID、破解激活、绕过苹果签名等任何违规功能。**
> 固件元数据仅用于判断苹果是否仍在签名，下载地址全部指向 Apple 官方 CDN。本工具不托管、不修改、不重新分发任何固件。

---

## 项目介绍

`idevicerestore` 是 libimobiledevice 社区对 iOS 恢复流程的完整开源实现，但它是一个命令行工具，缺少面向普通用户的引导、校验与安全门控。本项目给它装上「护栏」：所有危险操作集中到 `SafetyGuard`，签名失效、固件校验失败、电量不足直接禁用刷机；保资料升级强制提示备份，完整刷机必须输入确认文字。

## 功能特性

- **设备识别与驱动检测**：正常 / 恢复 / DFU 三态识别；读取机型、ECID、iOS 版本、序列号、激活状态；Apple Mobile Device Service 检测与官方驱动引导；电量低于 20% 拦截。
- **官方固件管理**：实时查询当前机型仍被签名的官方版本；仅接受 Apple 官方 CDN 直链；流式下载显示进度与速度；本地 IPSW 导入并校验 SHA1 与官方一致。
- **无损刷机引擎**：保资料升级（默认更新，尽量保留数据）与完整刷机（`--erase` 清空）；刷机前强制备份提示；解压 / 验证 / 写入 / 重启全阶段日志可视；失败后设备通常停留在恢复模式，可直接重刷救砖。
- **辅助工具集**：一键进入 / 退出恢复模式；按机型系列提供 DFU 分步引导；备份目录管理、完整性复验与选择性导出；常见错误码自动解析。
- **诊断与日志**：完整日志滚动保存，一键导出诊断包；异常自动生成诊断报告；内置 FAQ 覆盖绝大多数刷机报错。
- **中英双语界面**：默认中文，工具栏「语言」下拉框即时切换；确认文字随语言同步（中文「确认执行」/ 英文 `CONFIRM`）。
- **一键刷 iOS / iPadOS**：目标版本覆盖 iOS 1 至最新版（iOS 27）；系统按设备型号、当前系统、Apple 签名状态和电量给出兼容性结论；流程自动完成签名查询、官方 IPSW 下载、SHA1 校验、备份与刷机。
- **iPad 完整适配**：iPad / iPadOS 作为一等设备支持，覆盖 iPad、iPad Air、iPad Pro、iPad mini 的识别、官方 IPSW 刷机与 DFU 分步引导。

## 界面预览

```
┌──────────────────────────────────────────────────────────────────────┐
│ ⚠ 免责声明：刷机有风险！仅使用苹果官方 IPSW，不提供越狱/绕 ID 功能。  │
│ 工作模式：[保资料升级 ▼]  语言：[中文 ▼]   [重新检测设备]             │
│ ┌ 设备状态 ────────────────────────────────────────────────────────┐ │
│ │ 状态: 正常模式  机型: iPhone 13 Pro  代号: iPhone14,2  iOS:17.5.1 │ │
│ └──────────────────────────────────────────────────────────────────┘ │
│ [设备与驱动][固件与签名][备份管理][刷机][DFU 指南][日志]              │
│ 刷机页：签名版本表 + 备份勾选 + 阶段进度 + 开始/重刷                   │
└──────────────────────────────────────────────────────────────────────┘
```

## 下载地址

- 源码：`git clone https://github.com/fandai-VIP/iOS-Flash-Tool.git`
- 稳定版 exe：仓库右侧 **Releases** 页面（Tag 自动构建并附带 SHA256 校验码）。
- libimobiledevice 工具：按 [bin/README.md](bin/README.md) 自行放置官方稳定版二进制。

## 依赖说明

| 依赖 | 用途 | 是否随仓库分发 |
| --- | --- | --- |
| Python 3.10+ | 运行源码 | 否 |
| PyQt5 | 桌面界面 | 通过 pip 安装 |
| PyInstaller | 打包单文件 exe | 通过 pip 安装 |
| libimobiledevice / idevicerestore | 设备通信与刷机引擎 | 否，需自行放入 `bin/` |
| Apple Mobile Device Service | Windows USB 驱动服务 | 否，随 iTunes / Apple 驱动安装 |

## 快速开始

```bat
git clone https://github.com/fandai-VIP/iOS-Flash-Tool.git
cd iOS-Flash-Tool
pip install -r requirements.txt
python -m src.main
```

详细步骤见 [使用教程](docs/使用教程.md)，DFU 操作见 [DFU 引导指南](docs/DFU引导指南.md)，刷机失败先看 [常见报错解决](docs/常见报错解决.md)。

打包与发布见 [打包与发布指南](docs/打包与发布指南.md)。

## 安全红线

1. 仅支持苹果官方 IPSW，禁止修改固件、自定义固件与越狱。
2. 仅允许刷入仍在签名的版本，绝不绕过苹果签名机制。
3. 保资料升级前必须提示备份，且不承诺 100% 数据保留。
4. 所有刷机操作必须二次确认；完整刷机需手动输入确认文字并弹出红色强警告。
5. 不提供绕 ID、破解激活锁或任何违反 Apple 服务条款的功能。

这些规则实现在 `src/core/safety.py` 与 `src/core/firmware.py`，社区修改时不得绕过。

## 项目结构

```
ios-flash-tool/
├── src/
│   ├── ui/          # PyQt5 界面层
│   ├── core/        # 设备、固件、备份、刷机、安全门控
│   └── utils/       # 校验、签名查询辅助、日志、错误解析、i18n
├── bin/             # 放置 libimobiledevice 官方稳定版二进制
├── docs/            # 使用教程、DFU 指南、报错解决、免责声明、打包发布
├── .github/workflows/
├── .github/ISSUE_TEMPLATE/
├── README.md / README_EN.md
├── LICENSE
├── requirements.txt
├── build.bat
└── CONTRIBUTING.md / CONTRIBUTING_EN.md
```

## 工具矩阵

- Android 通用刷机工具：[android-flash-tool](https://github.com/fandai-VIP/android-flash-tool)
- iOS 官方固件刷机工具：本仓库

## 免责声明

本项目按「原样」提供，不提供任何明示或暗示担保。刷机属于高风险操作，**请自行承担全部后果**。完整文本见 [docs/免责声明.md](docs/免责声明.md)。

## 贡献指南

欢迎 Issue 与 Pull Request。请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)，遵守 PEP8，并附真实设备测试记录与脱敏日志。

## 许可证

本项目采用 [MIT License](LICENSE)。`libimobiledevice` 与 `idevicerestore` 为独立开源项目，遵循各自许可证（LGPL-3.0），本项目仅调用其命令行工具，不修改其源码。
