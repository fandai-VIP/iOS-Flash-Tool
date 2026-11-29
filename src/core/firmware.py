"""固件管理：签名状态查询、Apple CDN 下载、SHA1 校验。

合规说明：
- 签名元数据来自公开的 ipsw.me 接口，仅用于判断 Apple 是否仍在签名；
- 固件下载地址必须指向 Apple 官方 CDN；
- 本工具不托管、不修改、不生成任何 IPSW，仅做下载与校验。
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from ..utils import paths
from ..utils.checksum import verify_hash
from ..utils.logger import get_logger

log = get_logger("firmware")

SIGNING_API = "https://api.ipsw.me/v4/device/{identifier}?type=ipsw"
USER_AGENT = "iOS-Flash-Tool/1.0 (open source; official IPSW only)"
ProgressCallback = Callable[[int, int, float], None]

APPLE_HOSTS = ("apple.com", "cdn-apple.com")


@dataclass
class FirmwareInfo:
    """一条官方固件记录。"""

    identifier: str
    version: str
    build: str
    url: str
    sha1: str
    size: int
    signed: bool

    @property
    def filename(self) -> str:
        return self.url.rsplit("/", 1)[-1] or f"{self.identifier}_{self.version}.ipsw"


def is_official_url(url: str) -> bool:
    """仅接受 Apple 官方 CDN 域名，防止第三方固件混入。"""
    try:
        host = urllib.parse.urlparse(url).hostname or ""
    except ValueError:
        return False
    return any(host == suffix or host.endswith("." + suffix) for suffix in APPLE_HOSTS)


class FirmwareManager:
    """签名查询 + 官方固件下载 + 校验。"""

    def __init__(self, timeout: int = 30) -> None:
        self.timeout = timeout

    def query_signed(self, identifier: str) -> List[FirmwareInfo]:
        """列出当前机型仍被 Apple 签名的官方版本。"""
        if not identifier:
            return []
        url = SIGNING_API.format(identifier=urllib.parse.quote(identifier, safe=""))
        request = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        firmwares: List[FirmwareInfo] = []
        for item in payload.get("firmwares", []):
            download_url = item.get("url", "")
            if not item.get("signed") or not is_official_url(download_url):
                continue
            firmwares.append(
                FirmwareInfo(
                    identifier=identifier,
                    version=item.get("version", ""),
                    build=item.get("buildid", ""),
                    url=download_url,
                    sha1=(item.get("sha1") or "").lower(),
                    size=int(item.get("size") or 0),
                    signed=True,
                )
            )
        log.info("signed firmwares for %s: %s", identifier, [f.version for f in firmwares])
        return firmwares

    def verify_local(self, path: Path, expected_sha1: str) -> Tuple[bool, str]:
        """校验本地 IPSW 的 SHA1 是否与官方一致。"""
        return verify_hash(Path(path), expected_sha1, "sha1")

    def import_local(self, path: Path, expected_sha1: str = "") -> Tuple[FirmwareInfo, bool]:
        """导入本地 IPSW；返回固件信息与校验结果。"""
        file_path = Path(path)
        ok, actual = self.verify_local(file_path, expected_sha1)
        info = FirmwareInfo(
            identifier="",
            version=file_path.stem,
            build="",
            url=file_path.resolve().as_uri(),
            sha1=actual,
            size=file_path.stat().st_size,
            signed=False,
        )
        return info, ok

    def download(
        self,
        firmware: FirmwareInfo,
        destination: Optional[Path] = None,
        progress: Optional[ProgressCallback] = None,
    ) -> Path:
        """从 Apple CDN 下载固件，边下载边计算 SHA1，失败即删除残片。"""
        if not is_official_url(firmware.url):
            raise ValueError("Only Apple official CDN URLs are allowed")
        target_dir = Path(destination) if destination else paths.downloads_dir()
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / firmware.filename
        partial = target.with_suffix(target.suffix + ".part")
        request = urllib.request.Request(
            firmware.url, headers={"User-Agent": USER_AGENT}
        )
        downloaded = 0
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response, partial.open("wb") as handle:
                total = int(response.headers.get("Content-Length") or firmware.size or 0)
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    handle.write(chunk)
                    downloaded += len(chunk)
                    elapsed = max(time.monotonic() - started, 0.001)
                    speed = downloaded / elapsed
                    if progress:
                        progress(downloaded, total, speed)
            ok, actual = verify_hash(partial, firmware.sha1, "sha1")
            if firmware.sha1 and not ok:
                raise ValueError(f"SHA1 mismatch: expected {firmware.sha1}, got {actual}")
            partial.replace(target)
            log.info("downloaded %s (%s bytes)", target.name, downloaded)
            return target
        except Exception:
            if partial.exists():
                partial.unlink()
            raise
