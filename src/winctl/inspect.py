from __future__ import annotations

from .windows import active_window


def inspect_active_window(max_depth: int = 3) -> dict[str, object]:
    try:
        from pywinauto import Desktop
    except Exception as exc:  # pragma: no cover - dependency dependent
        return {
            "available": False,
            "error": "pywinauto is not installed. Install with: python -m pip install -e .[inspect]",
            "details": str(exc),
        }

    info = active_window()
    if info is None:
        return {"available": True, "error": "No active window"}

    try:
        window = Desktop(backend="uia").window(handle=info.hwnd)
        root = window.wrapper_object()
    except Exception as exc:
        return {
            "available": True,
            "window": info.as_dict(),
            "error": f"Unable to inspect active window: {exc}",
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
        item = {
            "name": safe_call(control.window_text),
            "control_type": safe_call(lambda: control.friendly_class_name()),
            "automation_id": safe_call(lambda: control.element_info.automation_id),
            "class_name": safe_call(lambda: control.element_info.class_name),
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


def safe_call(callback):
    try:
        value = callback()
    except Exception:
        return None
    return value
