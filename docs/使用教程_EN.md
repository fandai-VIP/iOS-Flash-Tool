# User Guide

[中文](使用教程.md) | English

> ⚠ Flashing is risky. Read this guide and the [Disclaimer](免责声明_EN.md) fully before starting, and make sure important data is backed up.

## 0. Prepare the Environment

1. Install Python 3.10+ (only for running from source; skip for the Release exe).
2. Place official stable libimobiledevice tools as described in [bin/README_EN.md](../bin/README_EN.md).
3. Install iTunes or the Apple device driver and ensure **Apple Mobile Device Service** is running.
4. Use an original or MFi-certified cable and a rear USB port on the motherboard.

## 1. Launch the Program

```bat
python -m src.main
```

Or double-click `dist/IOSFlashTool.exe`. A disclaimer banner stays at the top and a confirmation dialog appears on first launch.

### Switching Language

The toolbar next to **Flash mode** has a **Language** drop-down:

- **中文**: the default language.
- **English**: menus, buttons, hints, safety-block reasons, and log messages switch instantly.

The preference is saved to the config file and restored on next launch. **The token required for high-risk operations changes with the language**: `确认执行` in Chinese, `CONFIRM` in English.

## 2. Detect the Device

Open **Device & Drivers** and click **Detect**. The tool reads:

| Field | Description |
| --- | --- |
| State | Normal / Recovery / DFU |
| Model | Common model name mapped from ProductType |
| Codename | The ProductType; firmware must match it |
| iOS Version | Current system version |
| ECID | Used for TSS signing requests |
| Battery | Below 20% blocks flashing; if unreadable, confirm manually |

If the driver service is not running, click **Detect & Repair Drivers** for official guidance.

## 3. Signing and Firmware

Open **Firmware & Signing**:

1. Click **Query Signing Status** to list versions still signed by Apple for the device codename.
2. Select a version and click **Download Selected IPSW**. It streams from Apple's CDN and verifies SHA1.
3. To use an existing IPSW, click **Import Local IPSW**; the tool tries to match it to the signed list and verifies SHA1.

Flashing is disabled when:

- the version is no longer signed;
- the SHA1 does not match Apple's record;
- the download URL is not an Apple official CDN.

## 4. Backup

Open **Backup** and click **Full Device Backup**.

- The folder is named `model_timestamp` and contains `.ift_manifest.json` for integrity checks.
- Click **Verify Backup** to confirm files are intact.
- Selecting a backup lists files from `Manifest.db`; use **Export Selected Files** to export one.

> `idevicebackup2` cannot selectively restore individual files back to a device. This tool offers selective export only and does not fake a selective-restore capability.

## 5. Flash

### Preserve Data (default)

1. Select **Preserve Data Update** in the mode drop-down.
2. Verify firmware; tick the backup and battery confirmations.
3. Click **Build Flash Plan** and check model and firmware version.
4. Click **Start Flash** and confirm each dialog.

Preserve-data updates try to keep user data but **do not guarantee 100% retention**. Any system upgrade carries data risk.

### Full Restore (Erase)

1. Select **Full Restore (Erase)**.
2. A red warning appears and requires typing the token: `确认执行` in Chinese / `CONFIRM` in English.
3. Every flash still requires secondary confirmation.

A full restore invokes `idevicerestore --erase` and permanently erases all data.

Do not disconnect USB or close the program while flashing. The log shows extract / verify / write / reboot phases.

## 6. Failure and Rescue

A failed flash usually leaves the device in Recovery mode — **this alone does not brick it**:

1. Keep the device connected and confirm it is still detected.
2. Click **Retry Flash (Rescue)** on the Flash tab to re-flash the same signed firmware.
3. On repeated failure, export diagnostics and check the [FAQ](常见报错解决_EN.md) before filing an Issue.
4. If you have a full backup, restore it from the Backup tab (with confirmation).

## 7. DFU Mode

If the device cannot enter Recovery mode, follow the [DFU Guide](DFU引导指南_EN.md); button combinations vary by model.

## 8. Export Diagnostics

**Log** tab → **Export Diagnostics**, and attach the generated zip to a GitHub Issue. Review and remove serial numbers, IMEIs, and ECIDs before submitting.
