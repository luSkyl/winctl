from __future__ import annotations

import os
import shlex
import subprocess
import csv
import time
from io import StringIO
from dataclasses import dataclass
from typing import Iterable

from . import winapi

SW_RESTORE = 9


@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    title: str
    class_name: str
    pid: int
    process_name: str | None
    rect: winapi.Rect
    visible: bool
    minimized: bool

    def as_dict(self) -> dict[str, object]:
        return {
            "hwnd": self.hwnd,
            "title": self.title,
            "class_name": self.class_name,
            "pid": self.pid,
            "process_name": self.process_name,
            "rect": self.rect.as_dict(),
            "visible": self.visible,
            "minimized": self.minimized,
        }


def _parse_tasklist_csv_line(line: str) -> list[str]:
    try:
        return next(csv.reader(StringIO(line)))
    except Exception:
        return [part.strip().strip('"') for part in line.split(",")]


def process_names() -> dict[int, str]:
    try:
        output = subprocess.check_output(
            ["tasklist", "/FO", "CSV", "/NH"],
            text=True,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).strip()
    except Exception:
        return {}
    names: dict[int, str] = {}
    for line in output.splitlines():
        if not line or line.startswith("INFO:"):
            continue
        parts = _parse_tasklist_csv_line(line)
        if len(parts) < 2:
            continue
        try:
            names[int(parts[1])] = parts[0]
        except ValueError:
            continue
    return names


def process_name(pid: int, cache: dict[int, str] | None = None) -> str | None:
    if pid <= 0:
        return None
    if cache is not None:
        return cache.get(pid)
    return process_names().get(pid)


def info_for_hwnd(hwnd: int, process_cache: dict[int, str] | None = None) -> WindowInfo:
    pid = winapi.get_window_thread_process_id(hwnd)
    return WindowInfo(
        hwnd=hwnd,
        title=winapi.get_window_text(hwnd),
        class_name=winapi.get_class_name(hwnd),
        pid=pid,
        process_name=process_name(pid, process_cache),
        rect=winapi.get_window_rect(hwnd),
        visible=winapi.is_window_visible(hwnd),
        minimized=winapi.is_iconic(hwnd),
    )


def active_window() -> WindowInfo | None:
    hwnd = winapi.get_foreground_window()
    if not hwnd:
        return None
    return info_for_hwnd(hwnd)


def visible_windows(include_empty_titles: bool = False) -> list[WindowInfo]:
    result: list[WindowInfo] = []
    process_cache = process_names()
    for hwnd in winapi.enum_windows():
        try:
            info = info_for_hwnd(hwnd, process_cache)
        except OSError:
            continue
        if not info.visible:
            continue
        if info.rect.width <= 0 or info.rect.height <= 0:
            continue
        if not include_empty_titles and not info.title.strip():
            continue
        result.append(info)
    return result


def find_window_by_title(title: str, exact: bool = False) -> WindowInfo | None:
    needle = title.casefold()
    for info in visible_windows(include_empty_titles=False):
        haystack = info.title.casefold()
        if (exact and haystack == needle) or (not exact and needle in haystack):
            return info
    return None


def find_window_by_hwnd(hwnd: int) -> WindowInfo | None:
    if hwnd <= 0:
        return None
    try:
        info = info_for_hwnd(hwnd)
    except OSError:
        return None
    if not info.visible or info.rect.width <= 0 or info.rect.height <= 0:
        return None
    return info


def resolve_window(hwnd: int | None = None, title: str | None = None, exact: bool = False) -> WindowInfo | None:
    if hwnd is not None:
        return find_window_by_hwnd(hwnd)
    if title:
        return find_window_by_title(title, exact=exact)
    return active_window()


def focus_window(title: str, exact: bool = False) -> WindowInfo | None:
    info = find_window_by_title(title, exact=exact)
    if info is None:
        return None
    if info.minimized:
        winapi.show_window(info.hwnd, SW_RESTORE)
    winapi.force_foreground_window(info.hwnd)
    return info_for_hwnd(info.hwnd)


def wait_for_window(title: str, timeout: float = 10.0, exact: bool = False, poll_interval: float = 0.25) -> WindowInfo | None:
    deadline = time.monotonic() + max(0.0, timeout)
    while True:
        info = find_window_by_title(title, exact=exact)
        if info is not None:
            return info
        if time.monotonic() >= deadline:
            return None
        time.sleep(max(0.05, poll_interval))


def launch(command: str | Iterable[str]) -> int:
    if isinstance(command, str):
        parts = shlex.split(command, posix=False)
        if len(parts) == 1:
            process = subprocess.Popen(parts)
        else:
            process = subprocess.Popen(command, shell=True)
    else:
        process = subprocess.Popen(list(command))
    return int(process.pid)


def active_window_json() -> dict[str, object] | None:
    info = active_window()
    return None if info is None else info.as_dict()


def current_process_id() -> int:
    return os.getpid()
