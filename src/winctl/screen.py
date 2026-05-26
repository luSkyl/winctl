from __future__ import annotations

import ctypes
import struct
import time
from pathlib import Path

from . import winapi

BI_RGB = 0
SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0
PW_RENDERFULLCONTENT = 0x00000002
WINDOW_CAPTURE_BACKENDS = ("auto", "printwindow", "bitblt")


def screen_info() -> dict[str, object]:
    rect = winapi.virtual_screen_rect()
    return {"rect": rect.as_dict(), "width": rect.width, "height": rect.height}


def _write_bmp(path: Path, width: int, height: int, bgra_bytes: bytes) -> None:
    row_stride = width * 4
    pixel_data_size = row_stride * height
    file_header_size = 14
    dib_header_size = 40
    offset = file_header_size + dib_header_size
    file_size = offset + pixel_data_size

    file_header = struct.pack("<2sIHHI", b"BM", file_size, 0, 0, offset)
    dib_header = struct.pack(
        "<IIIHHIIIIII",
        dib_header_size,
        width,
        height,
        1,
        32,
        BI_RGB,
        pixel_data_size,
        2835,
        2835,
        0,
        0,
    )
    with path.open("wb") as file:
        file.write(file_header)
        file.write(dib_header)
        file.write(bgra_bytes)


def screenshot(path: Path, rect: winapi.Rect | None = None) -> dict[str, object]:
    target = rect or winapi.virtual_screen_rect()
    width = target.width
    height = target.height
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid screenshot dimensions: {width}x{height}")

    user32 = winapi.user32
    gdi32 = winapi.gdi32
    screen_dc = user32.GetDC(0)
    if not screen_dc:
        raise OSError(winapi.get_last_error(), "GetDC failed")

    memory_dc = 0
    bitmap = 0
    old_object = 0
    try:
        memory_dc = gdi32.CreateCompatibleDC(screen_dc)
        if not memory_dc:
            raise OSError(winapi.get_last_error(), "CreateCompatibleDC failed")
        bitmap = gdi32.CreateCompatibleBitmap(screen_dc, width, height)
        if not bitmap:
            raise OSError(winapi.get_last_error(), "CreateCompatibleBitmap failed")
        old_object = gdi32.SelectObject(memory_dc, bitmap)
        if not gdi32.BitBlt(memory_dc, 0, 0, width, height, screen_dc, target.left, target.top, SRCCOPY):
            raise OSError(winapi.get_last_error(), "BitBlt failed")

        bitmap_info = winapi.BITMAPINFO()
        bitmap_info.bmiHeader.biSize = ctypes.sizeof(winapi.BITMAPINFOHEADER)
        bitmap_info.bmiHeader.biWidth = width
        bitmap_info.bmiHeader.biHeight = height
        bitmap_info.bmiHeader.biPlanes = 1
        bitmap_info.bmiHeader.biBitCount = 32
        bitmap_info.bmiHeader.biCompression = BI_RGB
        buffer_size = width * height * 4
        buffer = ctypes.create_string_buffer(buffer_size)

        rows = gdi32.GetDIBits(
            memory_dc,
            bitmap,
            0,
            height,
            buffer,
            ctypes.byref(bitmap_info),
            DIB_RGB_COLORS,
        )
        if rows != height:
            raise OSError(winapi.get_last_error(), "GetDIBits failed")

        path.parent.mkdir(parents=True, exist_ok=True)
        _write_bmp(path, width, height, buffer.raw)
        return {
            "path": str(path),
            "format": "bmp",
            "width": width,
            "height": height,
            "rect": target.as_dict(),
            "captured_at_ms": int(time.time() * 1000),
        }
    finally:
        if old_object and memory_dc:
            gdi32.SelectObject(memory_dc, old_object)
        if bitmap:
            gdi32.DeleteObject(bitmap)
        if memory_dc:
            gdi32.DeleteDC(memory_dc)
        user32.ReleaseDC(0, screen_dc)


def screenshot_window(path: Path, hwnd: int, backend: str = "auto", allow_fallback: bool = True) -> dict[str, object]:
    if backend not in WINDOW_CAPTURE_BACKENDS:
        raise ValueError(f"Unsupported window capture backend: {backend}")
    rect = winapi.get_window_rect(hwnd)
    diagnostics: list[dict[str, object]] = []
    if backend in {"auto", "printwindow"}:
        try:
            result = _print_window_screenshot(path, hwnd, rect)
            result["requested_backend"] = backend
            result["diagnostics"] = diagnostics
            return result
        except Exception as exc:
            diagnostics.append({"backend": "printwindow", "ok": False, "error": str(exc), "exception": type(exc).__name__})
            if backend == "printwindow" or not allow_fallback:
                raise
    shot = screenshot(path, rect=rect)
    shot.update(
        {
            "backend": "bitblt",
            "requested_backend": backend,
            "window_hwnd": int(hwnd),
            "occlusion_safe": False,
            "minimized_safe": False,
            "fallback_from": "printwindow" if diagnostics else None,
            "diagnostics": diagnostics,
        }
    )
    return shot


def _print_window_screenshot(path: Path, hwnd: int, rect: winapi.Rect) -> dict[str, object]:
    width = rect.width
    height = rect.height
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid window screenshot dimensions: {width}x{height}")
    user32 = winapi.user32
    gdi32 = winapi.gdi32
    screen_dc = user32.GetDC(0)
    if not screen_dc:
        raise OSError(winapi.get_last_error(), "GetDC failed")
    memory_dc = 0
    bitmap = 0
    old_object = 0
    try:
        memory_dc = gdi32.CreateCompatibleDC(screen_dc)
        if not memory_dc:
            raise OSError(winapi.get_last_error(), "CreateCompatibleDC failed")
        bitmap = gdi32.CreateCompatibleBitmap(screen_dc, width, height)
        if not bitmap:
            raise OSError(winapi.get_last_error(), "CreateCompatibleBitmap failed")
        old_object = gdi32.SelectObject(memory_dc, bitmap)
        if not winapi.print_window(hwnd, memory_dc, PW_RENDERFULLCONTENT):
            raise OSError(winapi.get_last_error(), "PrintWindow failed")

        bitmap_info = winapi.BITMAPINFO()
        bitmap_info.bmiHeader.biSize = ctypes.sizeof(winapi.BITMAPINFOHEADER)
        bitmap_info.bmiHeader.biWidth = width
        bitmap_info.bmiHeader.biHeight = height
        bitmap_info.bmiHeader.biPlanes = 1
        bitmap_info.bmiHeader.biBitCount = 32
        bitmap_info.bmiHeader.biCompression = BI_RGB
        buffer_size = width * height * 4
        buffer = ctypes.create_string_buffer(buffer_size)
        rows = gdi32.GetDIBits(memory_dc, bitmap, 0, height, buffer, ctypes.byref(bitmap_info), DIB_RGB_COLORS)
        if rows != height:
            raise OSError(winapi.get_last_error(), "GetDIBits failed")
        path.parent.mkdir(parents=True, exist_ok=True)
        _write_bmp(path, width, height, buffer.raw)
        return {
            "path": str(path),
            "format": "bmp",
            "width": width,
            "height": height,
            "rect": rect.as_dict(),
            "captured_at_ms": int(time.time() * 1000),
            "backend": "printwindow",
            "window_hwnd": int(hwnd),
            "occlusion_safe": True,
            "minimized_safe": False,
        }
    finally:
        if old_object and memory_dc:
            gdi32.SelectObject(memory_dc, old_object)
        if bitmap:
            gdi32.DeleteObject(bitmap)
        if memory_dc:
            gdi32.DeleteDC(memory_dc)
        user32.ReleaseDC(0, screen_dc)
