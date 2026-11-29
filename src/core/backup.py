"""备份管理：idevicebackup2 整机备份 + Manifest.db 文件浏览与选择性导出。

合规说明：idevicebackup2 本身不支持「选择性还原到设备」，本模块不伪造该功能；
只提供 selective export，导出的文件如何处理由用户自行决定。
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from ..utils import paths
from ..utils.logger import get_logger
from .command import CommandResult, CommandRunner

log = get_logger("backup")

MANIFEST_NAME = ".ift_manifest.json"


@dataclass
class BackupFile:
    domain: str
    relative_path: str
    file_id: str

    @property
    def display(self) -> str:
        return f"{self.domain} / {self.relative_path}"


class BackupManager:
    """整机备份、完整性校验、文件浏览与导出。"""

    def __init__(self, runner: Optional[CommandRunner] = None) -> None:
        self.runner = runner or CommandRunner()
        self.tool = paths.tool_path("idevicebackup2")

    def available(self) -> bool:
        return Path(self.tool).is_file()

    def create_backup(
        self, udid: str, label: str = "device", on_line: Optional[Callable[[str], None]] = None
    ) -> Tuple[Path, CommandResult]:
        """执行整机备份，成功后写入完整性清单。"""
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = paths.backups_dir() / f"{label}_{stamp}"
        target.mkdir(parents=True, exist_ok=True)
        args = [self.tool, "backup", "--full", "-u", udid, str(target)]
        result = (
            self.runner.stream(args, on_line)
            if on_line
            else self.runner.run(args)
        )
        if result.ok:
            self._write_manifest(target)
        return target, result

    def restore_backup(
        self, udid: str, folder: Path, on_line: Optional[Callable[[str], None]] = None
    ) -> CommandResult:
        """整机还原；调用方必须先完成高风险确认。"""
        args = [self.tool, "restore", "-u", udid, str(folder)]
        return self.runner.stream(args, on_line) if on_line else self.runner.run(args)

    def list_backups(self) -> List[Path]:
        root = paths.backups_dir()
        if not root.exists():
            return []
        return sorted(
            (item for item in root.iterdir() if item.is_dir()),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )

    def _write_manifest(self, folder: Path) -> None:
        entries = {}
        for item in sorted(folder.rglob("*")):
            if item.is_file() and item.name != MANIFEST_NAME:
                entries[item.relative_to(folder).as_posix()] = hashlib.sha256(
                    item.read_bytes()
                ).hexdigest()
        (folder / MANIFEST_NAME).write_text(
            json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def verify_backup(self, folder: Path) -> bool:
        """按清单复验备份文件哈希。"""
        manifest_path = Path(folder) / MANIFEST_NAME
        if not manifest_path.exists():
            return False
        try:
            entries = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        for relative, expected in entries.items():
            item = Path(folder) / relative
            if not item.is_file():
                return False
            actual = hashlib.sha256(item.read_bytes()).hexdigest()
            if actual != expected:
                return False
        return True

    @staticmethod
    def _file_id_candidates(domain: str, relative: str) -> List[str]:
        """iOS 备份文件名由 domain/relativePath 派生，兼容两种历史算法。"""
        joined = f"{domain}-{relative}"
        return [
            hashlib.sha1(joined.encode("utf-8")).hexdigest(),
            hashlib.sha1((domain + relative).encode("utf-8")).hexdigest(),
        ]

    def _locate_file(self, folder: Path, item: BackupFile) -> Optional[Path]:
        for file_id in (item.file_id, *self._file_id_candidates(item.domain, item.relative_path)):
            candidate = folder / file_id[:2] / file_id
            if candidate.is_file():
                return candidate
        return None

    def list_files(self, folder: Path, limit: int = 5000) -> List[BackupFile]:
        """从 Manifest.db 读取可导出文件列表。"""
        db_path = Path(folder) / "Manifest.db"
        if not db_path.is_file():
            return []
        result: List[BackupFile] = []
        with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as connection:
            cursor = connection.execute(
                "SELECT fileID, domain, relativePath FROM Files LIMIT ?", (limit,)
            )
            for file_id, domain, relative in cursor:
                if not relative:
                    continue
                result.append(BackupFile(str(domain), str(relative), str(file_id)))
        return result

    def export_file(self, folder: Path, item: BackupFile, destination: Path) -> Path:
        """导出一个备份内文件到指定路径；不写回设备。"""
        source = self._locate_file(Path(folder), item)
        if source is None:
            raise FileNotFoundError(f"backup file not found: {item.display}")
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            raise FileExistsError(str(destination))
        shutil.copy2(source, destination)
        return destination
