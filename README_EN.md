# iOS Flash Tool

[中文](README.md) | English

> 📚 [Quick Navigation / 快捷跳转目录](INDEX.md) — Can't find the main program? Jump directly to `src/main.py` and all docs.

> A Windows desktop iOS flashing utility wrapping the open-source `libimobiledevice` / `idevicerestore` libraries. Open source, ad-free, no bundles, stability first.

> ## ⚠️ Disclaimer
>
> **Flashing is risky. Proceed with caution. For technical exchange only!** Improper operation may brick the device, permanently erase data, or void the warranty.
> The author and contributors are not liable for any device damage, data loss, or indirect damages.
> Read the full [Disclaimer](docs/免责声明_EN.md) before use and back up important data yourself.

> ## ✅ Compliance
>
> **This tool supports official Apple IPSW firmware only. It provides no jailbreak, iCloud/activation-lock bypass, or Apple signature bypass.**
> Signing metadata is used only to determine whether Apple still signs a version. All download URLs point to Apple's official CDN. The tool does not host, modify, or redistribute firmware.

---

## Introduction

`idevicerestore` is the libimobiledevice community's complete open-source implementation of the iOS restore flow, but it is a command-line tool without user guidance, verification, or safety gates. This project adds the guardrails: all dangerous operations go through `SafetyGuard`; flashing is disabled when signing expired, verification fails, or the battery is too low. Preserve-data updates require a backup prompt, and full restores require typed confirmation.

## Features

- **Device and driver detection**: normal / recovery / DFU modes; reads model, ECID, iOS version, serial, and activation state; checks Apple Mobile Device Service; blocks below 20% battery.
- **Official firmware management**: lists versions currently signed for the device; accepts Apple CDN URLs only; streams downloads with speed/progress; imports local IPSW with SHA1 verification against Apple's value.
- **Lossless flashing engine**: preserve-data update (default) and full restore (`--erase`); mandatory backup prompt; visible extract / verify / write / reboot phases; failures usually leave the device in Recovery mode for an immediate re-flash rescue.
- **Helper tools**: enter / exit Recovery; model-specific DFU guides; backup management, integrity verification, and selective export; automatic error-code explanations.
- **Diagnostics and logs**: rolling logs, one-click diagnostic export, crash reports for Issues, and an FAQ covering the vast majority of flashing errors.
- **Bilingual UI**: Chinese by default, instant switch via the toolbar Language drop-down; confirmation tokens follow the language (`确认执行` / `CONFIRM`).
- **One-Tap iOS / iPadOS Flash**: targets from iOS 1 to the latest (iOS 27). Compatibility is decided from the model, installed version, Apple signing status and battery level; the flow handles signing lookup, official IPSW download, SHA1 verification, backup and flashing.
- **Full iPad support**: iPad / iPadOS is a first-class device family, with detection, official IPSW flashing and DFU guides for iPad, iPad Air, iPad Pro and iPad mini.

## UI Preview

```
┌──────────────────────────────────────────────────────────────────────┐
│ ⚠ Disclaimer: flashing is risky. Official IPSW only; no bypass/jailbreak. │
│ Mode: [Preserve Data v]  Language: [English v]  [Rescan Device]       │
│ ┌ Device Status ────────────────────────────────────────────────────┐ │
│ │ State: Normal  Model: iPhone 13 Pro  Codename: iPhone14,2 iOS:17.5.1│
│ └──────────────────────────────────────────────────────────────────┘ │
│ [Device][Firmware][Backup][Flash][DFU Guide][Log]                    │
│ Flash tab: signed versions + backup gates + phases + Start/Rescue    │
└──────────────────────────────────────────────────────────────────────┘
```

## Downloads

- Source: `git clone https://github.com/fandai-VIP/iOS-Flash-Tool.git`
- Stable exe: the **Releases** page (tags build automatically with SHA256 checksums).
- libimobiledevice tools: place official stable binaries per [bin/README_EN.md](bin/README_EN.md).

## Dependencies

| Dependency | Purpose | Distributed? |
| --- | --- | --- |
| Python 3.10+ | Run from source | No |
| PyQt5 | Desktop UI | via pip |
| PyInstaller | Single-file exe | via pip |
| libimobiledevice / idevicerestore | Device I/O and restore engine | No, place in `bin/` |
| Apple Mobile Device Service | Windows USB driver service | No, from iTunes / Apple driver |

## Quick Start

```bat
git clone https://github.com/fandai-VIP/iOS-Flash-Tool.git
cd iOS-Flash-Tool
pip install -r requirements.txt
python -m src.main
```

See the [User Guide](docs/使用教程_EN.md), the [DFU Guide](docs/DFU引导指南_EN.md), and the [FAQ](docs/常见报错解决_EN.md). Build and release instructions: [Packaging & Release](docs/打包与发布指南_EN.md).

## Safety Rules

1. Official Apple IPSW only; no modified, custom, or jailbroken firmware.
2. Only signed versions may be flashed; Apple's signature mechanism is never bypassed.
3. Preserve-data upgrades must prompt for backup and do not guarantee 100% data retention.
4. Every flash requires secondary confirmation; a full restore requires a typed token and a red warning.
5. No iCloud/activation-lock bypass or other terms-violating features.

These rules live in `src/core/safety.py` and `src/core/firmware.py` and must not be bypassed.

## Project Structure

```
ios-flash-tool/
├── src/
│   ├── ui/          # PyQt5 UI
│   ├── core/        # Device, firmware, backup, flash, safety gate
│   └── utils/       # Hashing, logging, error explanations, i18n
├── bin/             # libimobiledevice stable binaries (user-provided)
├── docs/            # Guide, DFU, FAQ, disclaimer, packaging
├── .github/workflows/
├── .github/ISSUE_TEMPLATE/
├── README.md / README_EN.md
├── LICENSE
├── requirements.txt
├── build.bat
└── CONTRIBUTING.md / CONTRIBUTING_EN.md
```

## Tool Matrix

- Android flashing tool: [android-flash-tool](https://github.com/fandai-VIP/android-flash-tool)
- iOS official-firmware tool: this repository

## Disclaimer

Provided "as is", without express or implied warranty. Flashing is high-risk; **you accept all consequences**. Full text: [docs/免责声明_EN.md](docs/免责声明_EN.md).

## Contributing

Issues and PRs are welcome. Read [CONTRIBUTING_EN.md](CONTRIBUTING_EN.md), follow PEP8, and include real-device test records with sanitized logs.

## License

Released under the [MIT License](LICENSE). `libimobiledevice` and `idevicerestore` are independent projects under LGPL-3.0; this tool only invokes their CLI binaries and does not modify their source.
