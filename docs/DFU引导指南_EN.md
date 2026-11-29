# DFU Guide

[中文](DFU引导指南.md) | English

> DFU (Device Firmware Update) mode is used for low-level recovery when a device cannot boot normally. The screen must stay **completely black**. If the Apple logo appears, DFU was not entered.

## Before You Start

1. Power off the device.
2. Connect it with an original or MFi-certified cable.
3. Ensure Apple Mobile Device Service is running.
4. Open the **Device & Drivers** tab to watch the mode change.

## iPhone 8 and Newer (X / XS / 11 / 12 / 13 / 14 / 15 / 16 series)

1. Power off.
2. Quickly press and release **Volume Up**.
3. Quickly press and release **Volume Down**.
4. Immediately hold the **Side button** and do not release.
5. Keep holding until the screen stays black and the tool shows **DFU mode**.

> If the Apple logo appears, you held the Side button too long. Start again from step 1.

## iPhone 7 / 7 Plus

1. Power off.
2. Hold **Volume Down** and the **Side button** together.
3. As soon as the screen goes black, **release the Side button** and keep holding Volume Down for about 5 seconds.
4. Release when the tool shows **DFU mode**.

## iPhone 6s and Earlier (including iPhone SE 1st gen)

1. Power off.
2. Hold **Home** and the Side (or Top) button together for 10 seconds.
3. Release the Side (or Top) button and keep holding Home for about 5 seconds.
4. Release Home when the tool shows **DFU mode**.

## iPad Notes

iPads with a Home button follow the iPhone 6s procedure. Home-button-less iPad Pro / iPad Air 4 and newer follow the iPhone 8 procedure.

## After Entering DFU

1. Return to **Firmware & Signing** and pick a still-signed official version.
2. Build a plan on the **Flash** tab and start flashing.
3. The device reboots automatically when finished.

## Troubleshooting

- **Tool still shows not connected**: try another cable and USB port; reinstall the Apple driver.
- **Screen lights up with Apple logo**: DFU was not entered; repeat the steps.
- **irecovery permission error**: run the tool as Administrator.
- **DFU but flashing fails**: confirm the firmware is still signed and its SHA1 matches Apple's official value.
