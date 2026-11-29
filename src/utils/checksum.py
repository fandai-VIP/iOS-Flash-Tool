"""流式哈希工具：用于 IPSW 与备份文件完整性校验。"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Tuple


def hash_file(path: Path, algorithm: str = "sha1", chunk_size: int = 1024 * 1024) -> str:
    """流式计算文件哈希，避免大 IPSW 一次读入内存。"""
    digest = hashlib.new(algorithm)
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def verify_hash(
    path: Path, expected: str, algorithm: str = "sha1"
) -> Tuple[bool, str]:
    """返回 (是否匹配, 实际哈希)。expected 为空时视为校验失败。"""
    actual = hash_file(path, algorithm)
    return (bool(expected) and actual == expected.strip().lower(), actual)
