from __future__ import annotations

import ctypes
from ctypes import wintypes

from . import input as input_ctl
from . import winapi

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002


def set_text(text: str) -> None:
    user32 = winapi.user32
    kernel32 = winapi.kernel32
    data = text + "\0"
    bytes_needed = len(data.encode("utf-16-le"))
    if not user32.OpenClipboard(None):
        raise OSError(winapi.get_last_error(), "OpenClipboard failed")
    handle = None
    try:
        if not user32.EmptyClipboard():
            raise OSError(winapi.get_last_error(), "EmptyClipboard failed")
        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, bytes_needed)
        if not handle:
            raise OSError(winapi.get_last_error(), "GlobalAlloc failed")
        locked = kernel32.GlobalLock(handle)
        if not locked:
            raise OSError(winapi.get_last_error(), "GlobalLock failed")
        try:
            ctypes.memmove(locked, data.encode("utf-16-le"), bytes_needed)
        finally:
            kernel32.GlobalUnlock(handle)
        if not user32.SetClipboardData(CF_UNICODETEXT, handle):
            raise OSError(winapi.get_last_error(), "SetClipboardData failed")
        handle = None
    finally:
        user32.CloseClipboard()
        if handle:
            kernel32.GlobalFree(handle)


def paste_text(text: str) -> None:
    set_text(text)
    input_ctl.hotkey(["ctrl", "v"])
