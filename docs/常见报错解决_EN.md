# FAQ

[中文](常见报错解决.md) | English

> Before filing an Issue, export diagnostics from the **Log** tab and remove serial numbers, IMEIs, and ECIDs.

## Device Not Detected

1. Use an original or MFi-certified data cable (many cables are charge-only).
2. Use a rear USB port and avoid hubs.
3. Unlock the device and tap **Trust This Computer**.
4. Ensure Apple Mobile Device Service is running.
5. If Device Manager shows a yellow exclamation mark, reinstall the Apple driver.

## `bin/idevicerestore.exe` Not Found

Place official stable tools as described in [bin/README_EN.md](../bin/README_EN.md). The Release exe also needs binaries under `dist/bin/`.

## Signing Query Failed

- Check network access to `api.ipsw.me` (metadata only; no firmware is downloaded from there).
- Confirm the codename is correct; firmware must strictly match the ProductType.
- Do not force-flash when the query fails; retry on another network.

## Firmware Device Mismatch

The device declared by the firmware does not match the device codename. Download the official IPSW that strictly matches your ProductType; do not force-flash.

## SHA1 Mismatch / Verification Failed

- Confirm the download completed; re-download if necessary;
- Confirm the firmware came from Apple's official CDN;
- Do not use modified IPSW files.

The flash button stays disabled on verification failure. This is protection, not a bug.

## Blocked by Low Battery

The threshold is 20% and cannot be skipped. Charge the device. If the level cannot be read, tick the manual confirmation.

## Backup Failed: Unlock or Trust Required

The device must be unlocked and must trust this computer. If the backup is encrypted, handle the backup password first. Full backups are not possible in Recovery / DFU mode.

## Flash Failed Midway

1. Keep the device connected and confirm it is still in Recovery mode.
2. Click **Retry Flash (Rescue)** to re-flash the same signed firmware.
3. On repeated failure, export diagnostics and file an Issue.
4. Restore a full backup from the Backup tab if available.

## Error Code Quick Reference

| Keyword | Meaning | Action |
| --- | --- | --- |
| `not signed` / `TSS` | Apple no longer signs it | Re-query signed versions |
| `device not found` | Not connected or driver issue | Change cable/port, reinstall driver |
| `recovery` / `DFU` | Device in Recovery/DFU | Re-enter mode per guide or re-flash |
| `SHA1 mismatch` | Corrupt or modified firmware | Re-download from Apple CDN |
| `baseband` / `NOR` | Baseband write failed | Keep network, re-flash; file Issue if repeated |
| `USB` / `disconnect` | Connection lost | Use another cable and a rear USB port |
| `permission` | Insufficient privileges | Run as Administrator |

## About Activation Lock

This tool **does not bypass iCloud activation locks**. If the device shows an activation lock, use Apple official channels or your original proof of purchase.

## Are Logs Uploaded?

No. Logs stay local and exporting a zip requires you to choose the path. Review private information before filing an Issue.
