"""日志系统：滚动文件日志 + 控制台输出 + 一键导出诊断包。"""

from __future__ import annotations

import logging
import zipfile
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Iterable, Optional

from . import paths
from .i18n import tr

_LOGGER_NAME = "ios_flash_tool"
_configured = False


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """初始化全局日志器，重复调用安全。"""
    global _configured
    logger = logging.getLogger(_LOGGER_NAME)
    if _configured:
        return logger

    logger.setLevel(level)
    logger.propagate = False
    paths.logs_dir().mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        paths.logs_dir() / "ift.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.WARNING)
    logger.addHandler(console_handler)

    _configured = True
    logger.info(tr("日志系统已初始化"))
    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """获取子日志器。"""
    setup_logging()
    if not name:
        return logging.getLogger(_LOGGER_NAME)
    return logging.getLogger(f"{_LOGGER_NAME}.{name}")


def export_diagnostics(
    output_path: Path, extra_files: Optional[Iterable[Path]] = None
) -> Path:
    """把日志文件与可选文件打包为诊断 zip。"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(paths.logs_dir().glob("*.log"))
    if extra_files:
        files.extend(Path(item) for item in extra_files if Path(item).exists())
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for item in files:
            archive.write(item, arcname=item.name)
        archive.writestr(
            "README.txt",
            tr("iOS Flash Tool 诊断包。提交 Issue 前请检查并删除隐私信息。\n")
            + f"{tr('生成时间')}: {datetime.now().isoformat(timespec='seconds')}\n",
        )
    return output_path
