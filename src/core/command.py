"""子进程封装：所有外部命令均使用参数列表调用，绝不拼接 shell 字符串。"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Sequence

from ..utils.logger import get_logger

log = get_logger("command")


@dataclass
class CommandResult:
    """一次命令执行的结果。"""

    args: List[str]
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0

    @property
    def output(self) -> str:
        return "\n".join(part for part in (self.stdout, self.stderr) if part).strip()


class CommandRunner:
    """统一执行 libimobiledevice 系列命令。"""

    def __init__(self, timeout: int = 900) -> None:
        self.timeout = timeout

    @staticmethod
    def _args(args: Sequence[str]) -> List[str]:
        return [str(arg) for arg in args]

    def run(self, args: Sequence[str], timeout: Optional[int] = None) -> CommandResult:
        argv = self._args(args)
        log.debug("run: %s", " ".join(argv))
        try:
            completed = subprocess.run(
                argv,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout or self.timeout,
                shell=False,
                check=False,
            )
            return CommandResult(
                args=argv,
                returncode=completed.returncode,
                stdout=completed.stdout or "",
                stderr=completed.stderr or "",
            )
        except FileNotFoundError:
            message = f"executable not found: {argv[0]}"
            log.error(message)
            return CommandResult(argv, -2, "", message)
        except subprocess.TimeoutExpired as exc:
            message = f"command timed out: {argv[0]}"
            log.error(message)
            return CommandResult(argv, -3, exc.stdout or "", message)
        except OSError as exc:
            log.error("command failed: %s", exc)
            return CommandResult(argv, -1, "", str(exc))

    def stream(
        self,
        args: Sequence[str],
        on_line: Callable[[str], None],
        timeout: Optional[int] = None,
    ) -> CommandResult:
        """逐行输出执行结果，用于刷机与备份的进度展示。"""
        argv = self._args(args)
        log.debug("stream: %s", " ".join(argv))
        stdout_lines: List[str] = []
        try:
            with subprocess.Popen(
                argv,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                shell=False,
            ) as process:
                assert process.stdout is not None
                for line in process.stdout:
                    cleaned = line.rstrip("\r\n")
                    stdout_lines.append(cleaned)
                    on_line(cleaned)
                returncode = process.wait(timeout=timeout or self.timeout)
            return CommandResult(argv, returncode, "\n".join(stdout_lines), "")
        except FileNotFoundError:
            message = f"executable not found: {argv[0]}"
            log.error(message)
            return CommandResult(argv, -2, "", message)
        except subprocess.TimeoutExpired:
            message = f"command timed out: {argv[0]}"
            log.error(message)
            return CommandResult(argv, -3, "\n".join(stdout_lines), message)
        except OSError as exc:
            log.error("command failed: %s", exc)
            return CommandResult(argv, -1, "\n".join(stdout_lines), str(exc))

    def available(self, path: Path) -> bool:
        return Path(path).is_file()
