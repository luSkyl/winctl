from __future__ import annotations

from . import windows


def inspect_active_window(max_depth: int = 3) -> dict[str, object]:
    info = windows.active_window()
    if info is None:
        return {"available": True, "error": "No active window"}
    return inspect_window(hwnd=info.hwnd, max_depth=max_depth)


def inspect_window(hwnd: int | None = None, title: str | None = None, exact: bool = False, max_depth: int = 3) -> dict[str, object]:
    try:
        from pywinauto import Desktop
    except Exception as exc:  # pragma: no cover - dependency dependent
        return {
            "available": False,
            "error": "pywinauto is not installed. Install with: python -m pip install -e .[inspect]",
            "details": str(exc),
        }

    try:
        info = windows.info_for_hwnd(int(hwnd)) if hwnd is not None else windows.find_window_by_title(title or "", exact=exact)
    except Exception as exc:
        return {"available": True, "error": f"Unable to resolve window: {exc}", "hwnd": hwnd, "title": title}
    if info is None:
        return {"available": True, "error": "No matching window", "hwnd": hwnd, "title": title}

    try:
        window = Desktop(backend="uia").window(handle=info.hwnd)
        root = window.wrapper_object()
    except Exception as exc:
        return {
            "available": True,
            "window": info.as_dict(),
            "error": f"Unable to inspect window: {exc}",
        }

    def node_dict(control, depth: int) -> dict[str, object]:
        try:
            rect = control.rectangle()
            rectangle = {
                "left": rect.left,
                "top": rect.top,
                "right": rect.right,
                "bottom": rect.bottom,
                "width": rect.width(),
                "height": rect.height(),
            }
        except Exception:
            rectangle = None
        patterns = control_patterns(control)
        item = {
            "name": safe_call(control.window_text),
            "control_type": safe_call(lambda: control.friendly_class_name()),
            "automation_id": safe_call(lambda: control.element_info.automation_id),
            "class_name": safe_call(lambda: control.element_info.class_name),
            "runtime_id": safe_call(lambda: list(control.element_info.runtime_id)),
            "patterns": patterns,
            "rect": rectangle,
        }
        if depth < max_depth:
            try:
                children = control.children()
            except Exception:
                children = []
            item["children"] = [node_dict(child, depth + 1) for child in children[:80]]
            if len(children) > 80:
                item["truncated_children"] = len(children) - 80
        return item

    return {"available": True, "window": info.as_dict(), "tree": node_dict(root, 0)}


def control_patterns(control) -> list[str]:
    candidates = [
        ("InvokePattern", "iface_invoke"),
        ("ValuePattern", "iface_value"),
        ("SelectionItemPattern", "iface_selection_item"),
        ("ScrollPattern", "iface_scroll"),
    ]
    patterns: list[str] = []
    for name, attribute in candidates:
        try:
            getattr(control, attribute)
        except Exception:
            continue
        patterns.append(name)
    return patterns


def safe_call(callback):
    try:
        value = callback()
    except Exception:
        return None
    return value
