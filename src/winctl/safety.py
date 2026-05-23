from __future__ import annotations

import time
from pathlib import Path

from .paths import runs_dir

DEFAULT_DELAY_SECONDS = 0.35


def throttle(delay: float = DEFAULT_DELAY_SECONDS) -> None:
    if delay > 0:
        time.sleep(delay)


def dry_run_payload(command: str, args: dict[str, object]) -> dict[str, object]:
    return {"dry_run": True, "command": command, "args": args}


def latest_screenshot_path() -> Path:
    return runs_dir() / "latest.bmp"


def require_active_window(expect_title: str | None = None, expect_process: str | None = None) -> dict[str, object] | None:
    if not expect_title and not expect_process:
        return None
    from . import windows

    info = windows.active_window()
    if info is None:
        raise RuntimeError("No active window; expected window guard cannot be verified")

    if expect_title and expect_title.casefold() not in info.title.casefold():
        raise RuntimeError(f"Active window title mismatch: expected contains {expect_title!r}, got {info.title!r}")
    if expect_process:
        actual = info.process_name or ""
        expected = expect_process.casefold()
        actual_folded = actual.casefold()
        if expected != actual_folded and expected not in actual_folded:
            raise RuntimeError(f"Active window process mismatch: expected {expect_process!r}, got {actual!r}")
    return info.as_dict()
