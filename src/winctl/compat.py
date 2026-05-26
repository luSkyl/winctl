from __future__ import annotations

from collections import Counter
from typing import Any

from . import background, screen, windows
from .inspect import inspect_window
from .paths import runs_dir


def window_report(
    hwnd: int | None = None,
    title: str | None = None,
    exact: bool = False,
    capture_backend: str = "auto",
    allow_fallback: bool = True,
    include_screenshot: bool = True,
    max_depth: int = 5,
) -> dict[str, Any]:
    info = windows.resolve_window(hwnd=hwnd, title=title, exact=exact)
    if info is None:
        return {"ok": False, "error": "No matching window", "hwnd": hwnd, "title": title}

    capture = None
    if include_screenshot:
        try:
            shot = screen.screenshot_window(runs_dir() / "compat-window.bmp", info.hwnd, backend=capture_backend, allow_fallback=allow_fallback)
            capture = {"ok": True, **shot}
        except Exception as exc:
            capture = {"ok": False, "backend": capture_backend, "error": str(exc), "exception": type(exc).__name__}

    inspection = inspect_window(hwnd=info.hwnd, max_depth=max_depth)
    uia = _uia_summary(inspection)
    return {
        "ok": True,
        "window": info.as_dict(),
        "capture": capture,
        "uia": uia,
        "background": {
            "observe_supported": None if capture is None else bool(capture.get("ok")),
            "actions_supported": bool(uia.get("action_counts")),
            "action_counts": uia.get("action_counts", {}),
            "requires_foreground_likely": not bool(uia.get("action_counts")),
        },
        "recommendations": _recommendations(capture, uia),
    }


def _uia_summary(inspection: dict[str, Any]) -> dict[str, Any]:
    if not inspection.get("available"):
        return {"available": False, "error": inspection.get("error"), "details": inspection.get("details")}
    if inspection.get("error"):
        return {"available": True, "error": inspection.get("error")}
    tree = inspection.get("tree")
    if not isinstance(tree, dict):
        return {"available": True, "error": "No UIA tree returned"}

    pattern_counts: Counter[str] = Counter()
    control_counts: Counter[str] = Counter()
    total = 0
    for node in _walk_tree(tree):
        total += 1
        control_type = str(node.get("control_type") or "control")
        control_counts[control_type] += 1
        patterns = node.get("patterns") if isinstance(node.get("patterns"), list) else []
        for pattern in patterns:
            pattern_counts[str(pattern)] += 1
    action_counts: Counter[str] = Counter()
    for pattern, count in pattern_counts.items():
        action = background.PATTERN_ACTIONS.get(pattern)
        if action:
            action_counts[action] += count
    return {
        "available": True,
        "control_count": total,
        "control_counts": dict(sorted(control_counts.items())),
        "pattern_counts": dict(sorted(pattern_counts.items())),
        "action_counts": dict(sorted(action_counts.items())),
    }


def _walk_tree(node: dict[str, Any]):
    yield node
    for child in node.get("children", []) or []:
        if isinstance(child, dict):
            yield from _walk_tree(child)


def _recommendations(capture: dict[str, Any] | None, uia: dict[str, Any]) -> list[str]:
    recommendations: list[str] = []
    if capture is None:
        recommendations.append("Run with screenshot capture enabled to validate background observation.")
    elif not capture.get("ok"):
        recommendations.append("Window capture failed; use UIA-only inspection or retry with --capture-backend bitblt.")
    elif capture.get("backend") == "bitblt":
        recommendations.append("BitBlt capture is safe but may include occlusion; prefer printwindow when it works.")
    if not uia.get("available"):
        recommendations.append("Install pywinauto extras to inspect UIA patterns for background actions.")
    elif not uia.get("action_counts"):
        recommendations.append("No UIA action patterns found; background actions may return requires_foreground.")
    return recommendations
