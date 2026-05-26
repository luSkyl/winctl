from __future__ import annotations

from winctl import screen, winapi


def test_screenshot_window_auto_falls_back_to_bitblt(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(screen.winapi, "get_window_rect", lambda _hwnd: winapi.Rect(1, 2, 11, 22))

    def fail_printwindow(*_args, **_kwargs):
        raise RuntimeError("print failed")

    monkeypatch.setattr(screen, "_print_window_screenshot", fail_printwindow)
    monkeypatch.setattr(screen, "screenshot", lambda path, rect=None: {"path": str(path), "rect": rect.as_dict()})
    result = screen.screenshot_window(tmp_path / "window.bmp", 123, backend="auto")
    assert result["backend"] == "bitblt"
    assert result["fallback_from"] == "printwindow"
    assert result["diagnostics"][0]["backend"] == "printwindow"
