"""路径解析：所有目录都相对于项目根目录，便于源码运行与 PyInstaller 打包。"""

from __future__ import annotations

import sys
from pathlib import Path


def root_dir() -> Path:
    """项目根目录。打包后 exe 所在目录即根目录。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def bin_dir() -> Path:
    """libimobiledevice 系列命令行工具目录。"""
    directory = root_dir() / "bin"
    if getattr(sys, "frozen", False) and (root_dir() / "bin").exists():
        return root_dir() / "bin"
    if (root_dir() / "dist" / "bin").exists():
        return root_dir() / "dist" / "bin"
    return directory


def tool_path(name: str) -> Path:
    """返回平台对应的可执行文件完整路径。"""
    suffix = ".exe" if sys.platform.startswith("win") and not name.endswith(".exe") else ""
    return bin_dir() / (name + suffix)


def docs_dir() -> Path:
    return root_dir() / "docs"


def logs_dir() -> Path:
    return root_dir() / "logs"


def backups_dir() -> Path:
    return root_dir() / "backups"


def downloads_dir() -> Path:
    return root_dir() / "downloads"


def config_path() -> Path:
    return root_dir() / "config.json"
