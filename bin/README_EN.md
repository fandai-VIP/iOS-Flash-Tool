# libimobiledevice Tools Directory

[中文](README.md) | English

For licensing, size, and cross-platform build reasons, this repository **does not bundle** any libimobiledevice binaries.

Place the official stable executables in this directory (on Windows, `.exe` files):

- `idevice_id.exe`
- `ideviceinfo.exe`
- `idevicebackup2.exe`
- `idevicerestore.exe`
- `irecovery.exe`
- `ideviceenterrecovery.exe`

plus any DLLs they require.

Recommended sources: official libimobiledevice releases or community-maintained stable builds via MSYS2. **Do not use binaries from unknown sources.**

When building a release, `build.bat` copies the whole `bin` directory to `dist/bin/`, and the program reads its tools from there at runtime.
