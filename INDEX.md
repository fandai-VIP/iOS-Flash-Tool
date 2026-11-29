# 快捷跳转目录 / Quick Navigation

> 主程序入口是 `src/main.py`，不在仓库根目录。点击下面的链接可直接跳转到对应文件或目录。

## 中文目录

### 程序入口

| 快捷入口 | 说明 |
| --- | --- |
| [src/main.py](src/main.py) | 主程序入口（桌面快捷方式实际启动的就是它） |
| [src/core/](src/core/) | 设备识别、官方固件校验、备份、刷机、安全门控 |
| [src/ui/](src/ui/) | PyQt5 主窗口、DFU 分步引导、通用控件 |
| [src/utils/](src/utils/) | 中英双语 i18n、日志、配置、校验和、错误解析 |
| [bin/](bin/) | 外部工具放置目录与说明 |

### 文档

| 文档 | 说明 |
| --- | --- |
| [README.md](README.md) / [README_EN.md](README_EN.md) | 项目总览（中 / 英） |
| [使用教程](docs/使用教程.md) / [English](docs/使用教程_EN.md) | 保资料升级、完整刷机、备份流程 |
| [DFU 引导指南](docs/DFU引导指南.md) / [English](docs/DFU引导指南_EN.md) | 各机型进入 / 退出 DFU 的分步说明 |
| [常见报错解决](docs/常见报错解决.md) / [English](docs/常见报错解决_EN.md) | 错误码与失败场景排查 |
| [免责声明](docs/免责声明.md) / [English](docs/免责声明_EN.md) | 合规边界与刷机风险 |
| [打包与发布指南](docs/打包与发布指南.md) / [English](docs/打包与发布指南_EN.md) | 本地打包与 Release 流程 |

### 开发与发布

| 入口 | 说明 |
| --- | --- | 
| [requirements.txt](requirements.txt) | Python 依赖（PyQt5） |
| [build.bat](build.bat) | 本地打包脚本 |
| [config.json](config.json) | 默认配置 |
| [CONTRIBUTING.md](CONTRIBUTING.md) / [English](CONTRIBUTING_EN.md) | 贡献指南 |
| [GitHub Releases](https://github.com/fandai-VIP/iOS-Flash-Tool/releases) | 预编译版本下载 |
| [Android Flash Tool](https://github.com/fandai-VIP/android-flash-tool) | 工具矩阵中的 Android 刷机工具 |

---

## English

> The application entry point is `src/main.py` (not in the repository root). Use the links below to jump directly.

### Application

| Link | Description |
| --- | --- |
| [src/main.py](src/main.py) | Main entry point (launched by the desktop shortcut) |
| [src/core/](src/core/) | Device detection, official IPSW verification, backup, flashing, safety guard |
| [src/ui/](src/ui/) | PyQt5 main window, step-by-step DFU guide, shared widgets |
| [src/utils/](src/utils/) | Bilingual i18n, logging, config, checksums, error parsing |
| [bin/](bin/) | External tools folder and notes |

### Documentation

| Link | Description |
| --- | --- |
| [README.md](README.md) / [English](README_EN.md) | Project overview (ZH / EN) |
| [User Guide](docs/使用教程.md) / [English](docs/使用教程_EN.md) | Preserve-data update, full erase restore, backup workflow |
| [DFU Guide](docs/DFU引导指南.md) / [English](docs/DFU引导指南_EN.md) | Step-by-step DFU entry/exit by device series |
| [Troubleshooting](docs/常见报错解决.md) / [English](docs/常见报错解决_EN.md) | Error codes and failure scenarios |
| [Disclaimer](docs/免责声明.md) / [English](docs/免责声明_EN.md) | Compliance boundaries and flash risks |
| [Packaging & Release](docs/打包与发布指南.md) / [English](docs/打包与发布指南_EN.md) | Local build and release workflow |

### Development & Releases

| Link | Description |
| --- | --- |
| [requirements.txt](requirements.txt) | Python dependencies (PyQt5) |
| [build.bat](build.bat) | Local build script |
| [config.json](config.json) | Default configuration |
| [CONTRIBUTING.md](CONTRIBUTING.md) / [English](CONTRIBUTING_EN.md) | Contribution guide |
| [GitHub Releases](https://github.com/fandai-VIP/iOS-Flash-Tool/releases) | Prebuilt downloads |
| [Android Flash Tool](https://github.com/fandai-VIP/android-flash-tool) | Companion tool in the matrix |
