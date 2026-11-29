"""JSON 配置存储：保存语言、刷机模式、备份目录等用户偏好。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from . import paths


class Config:
    """轻量键值配置，写入失败时仅记录到内存，不影响主流程。"""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or paths.config_path()
        self.data: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            return
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
