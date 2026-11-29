# libimobiledevice 工具存放目录

中文 | [English](README_EN.md)

出于许可证、体积与跨平台构建原因，本仓库**不内置**任何 libimobiledevice 二进制文件。

请把以下官方稳定版工具的可执行文件放在本目录（Windows 下为 `.exe`）：

- `idevice_id.exe`
- `ideviceinfo.exe`
- `idevicebackup2.exe`
- `idevicerestore.exe`
- `irecovery.exe`
- `ideviceenterrecovery.exe`

以及它们运行所需的 DLL。

推荐来源：libimobiledevice 官方 Release 页面或 MSYS2 / 社区维护的稳定构建。**请勿使用来源不明的二进制**。

打包发布时，`build.bat` 会把整个 `bin` 目录复制到 `dist/bin/`，程序运行时自动从此处读取工具。
