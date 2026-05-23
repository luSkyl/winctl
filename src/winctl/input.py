from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

from . import winapi

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_ABSOLUTE = 0x8000


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", winapi.ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", winapi.ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", INPUT_UNION)]


winapi.user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
winapi.user32.SendInput.restype = wintypes.UINT


VK = {
    "backspace": 0x08,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "shift": 0x10,
    "ctrl": 0x11,
    "control": 0x11,
    "alt": 0x12,
    "pause": 0x13,
    "capslock": 0x14,
    "esc": 0x1B,
    "escape": 0x1B,
    "space": 0x20,
    "pageup": 0x21,
    "pagedown": 0x22,
    "end": 0x23,
    "home": 0x24,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "printscreen": 0x2C,
    "insert": 0x2D,
    "delete": 0x2E,
    "del": 0x2E,
    "win": 0x5B,
    "cmd": 0x5B,
    "meta": 0x5B,
    "apps": 0x5D,
    "numlock": 0x90,
    "scrolllock": 0x91,
    "semicolon": 0xBA,
    ";": 0xBA,
    "equals": 0xBB,
    "=": 0xBB,
    "comma": 0xBC,
    ",": 0xBC,
    "minus": 0xBD,
    "-": 0xBD,
    "period": 0xBE,
    ".": 0xBE,
    "slash": 0xBF,
    "/": 0xBF,
    "backtick": 0xC0,
    "`": 0xC0,
    "lbracket": 0xDB,
    "[": 0xDB,
    "backslash": 0xDC,
    "\\": 0xDC,
    "rbracket": 0xDD,
    "]": 0xDD,
    "quote": 0xDE,
    "'": 0xDE,
}

for number in range(10):
    VK[str(number)] = ord(str(number))
for letter in "abcdefghijklmnopqrstuvwxyz":
    VK[letter] = ord(letter.upper())
for index in range(1, 25):
    VK[f"f{index}"] = 0x70 + index - 1


def _send_input(inputs: list[INPUT]) -> None:
    array_type = INPUT * len(inputs)
    array = array_type(*inputs)
    sent = winapi.user32.SendInput(len(inputs), array, ctypes.sizeof(INPUT))
    if sent != len(inputs):
        raise OSError(winapi.get_last_error(), f"SendInput sent {sent}/{len(inputs)} events")


def _mouse_event(flags: int, data: int = 0) -> INPUT:
    item = INPUT()
    item.type = INPUT_MOUSE
    item.union.mi = MOUSEINPUT(0, 0, data, flags, 0, 0)
    return item


def _key_event(vk: int, key_up: bool = False) -> INPUT:
    item = INPUT()
    item.type = INPUT_KEYBOARD
    flags = KEYEVENTF_KEYUP if key_up else 0
    item.union.ki = KEYBDINPUT(vk, 0, flags, 0, 0)
    return item


def _unicode_event(char: str, key_up: bool = False) -> INPUT:
    item = INPUT()
    item.type = INPUT_KEYBOARD
    flags = KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if key_up else 0)
    item.union.ki = KEYBDINPUT(0, ord(char), flags, 0, 0)
    return item


def move(x: int, y: int) -> None:
    if not winapi.user32.SetCursorPos(int(x), int(y)):
        raise OSError(winapi.get_last_error(), "SetCursorPos failed")


def click(x: int, y: int, button: str = "left", clicks: int = 1, interval: float = 0.05) -> None:
    move(x, y)
    button = button.casefold()
    pairs = {
        "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
        "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
        "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
    }
    if button not in pairs:
        raise ValueError(f"Unsupported mouse button: {button}")
    down, up = pairs[button]
    for index in range(max(1, int(clicks))):
        _send_input([_mouse_event(down), _mouse_event(up)])
        if index < clicks - 1:
            time.sleep(interval)


def scroll(amount: int) -> None:
    _send_input([_mouse_event(MOUSEEVENTF_WHEEL, int(amount) * 120)])


def key_code(key: str) -> int:
    normalized = key.casefold().replace("_", "").replace("+", "plus")
    if normalized in VK:
        return VK[normalized]
    raise ValueError(f"Unsupported key: {key}")


def press_key(key: str) -> None:
    vk = key_code(key)
    _send_input([_key_event(vk), _key_event(vk, key_up=True)])


def hotkey(keys: list[str]) -> None:
    if not keys:
        raise ValueError("At least one key is required")
    codes = [key_code(key) for key in keys]
    events = [_key_event(code) for code in codes]
    events.extend(_key_event(code, key_up=True) for code in reversed(codes))
    _send_input(events)


def type_text(text: str, interval: float = 0.0) -> None:
    if interval <= 0:
        events: list[INPUT] = []
        for char in text:
            if char == "\n":
                events.extend([_key_event(VK["enter"]), _key_event(VK["enter"], key_up=True)])
            else:
                events.extend([_unicode_event(char), _unicode_event(char, key_up=True)])
        if events:
            _send_input(events)
        return
    for char in text:
        type_text(char)
        time.sleep(interval)


def cursor_position() -> tuple[int, int]:
    return winapi.cursor_position()
