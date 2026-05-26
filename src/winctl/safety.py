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


def check_active_window(expect_title: str | None = None, expect_process: str | None = None) -> dict[str, object]:
    from . import windows

    info = windows.active_window()
    checked_window = None if info is None else info.as_dict()
    guard = {
        "expect_title": expect_title,
        "expect_process": expect_process,
        "checked_window": checked_window,
        "passed": False,
    }
    if info is None:
        guard["error"] = "No active window; expected window guard cannot be verified"
        return guard

    if expect_title and expect_title.casefold() not in info.title.casefold():
        guard["error"] = f"Active window title mismatch: expected contains {expect_title!r}, got {info.title!r}"
        return guard
    if expect_process:
        actual = info.process_name or ""
        expected = expect_process.casefold()
        actual_folded = actual.casefold()
        if expected != actual_folded and expected not in actual_folded:
            guard["error"] = f"Active window process mismatch: expected {expect_process!r}, got {actual!r}"
            return guard
    guard["passed"] = True
    return guard


def require_active_window(expect_title: str | None = None, expect_process: str | None = None) -> dict[str, object] | None:
    if not expect_title and not expect_process:
        return None
    guard = check_active_window(expect_title, expect_process)
    if not guard.get("passed"):
        raise RuntimeError(str(guard.get("error") or "Active window guard failed"))
    return guard.get("checked_window") if isinstance(guard.get("checked_window"), dict) else None


def check_window(checked_window: dict[str, object] | None, expect_title: str | None = None, expect_process: str | None = None, label: str = "Target window") -> dict[str, object]:
    guard = {
        "expect_title": expect_title,
        "expect_process": expect_process,
        "checked_window": checked_window,
        "passed": False,
    }
    if checked_window is None:
        if not expect_title and not expect_process:
            guard["passed"] = True
        else:
            guard["error"] = f"No {label.casefold()} available; expected window guard cannot be verified"
        return guard

    title = str(checked_window.get("title") or "")
    if expect_title and expect_title.casefold() not in title.casefold():
        guard["error"] = f"{label} title mismatch: expected contains {expect_title!r}, got {title!r}"
        return guard
    if expect_process:
        actual = str(checked_window.get("process_name") or "")
        expected = expect_process.casefold()
        actual_folded = actual.casefold()
        if expected != actual_folded and expected not in actual_folded:
            guard["error"] = f"{label} process mismatch: expected {expect_process!r}, got {actual!r}"
            return guard
    guard["passed"] = True
    return guard
