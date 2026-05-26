from __future__ import annotations

from typing import Any

BACKGROUND_ACTION_BACKENDS = {
    "invoke": "uia.invoke",
    "set_value": "uia.value",
    "select": "uia.select",
    "scroll": "uia.scroll",
}
FOREGROUND_BACKENDS = {
    "click": "foreground.click",
    "move": "foreground.move",
    "type": "foreground.type",
    "paste": "foreground.paste",
    "hotkey": "foreground.hotkey",
    "key": "foreground.key",
    "scroll": "foreground.scroll",
    "focus": "foreground.focus",
    "click-token": "foreground.click",
    "click-text": "foreground.click",
    "launch": "foreground.launch",
}
PATTERN_ACTIONS = {
    "InvokePattern": "invoke",
    "ValuePattern": "set_value",
    "SelectionItemPattern": "select",
    "ScrollPattern": "scroll",
}


def token_background_capabilities(token: dict[str, object]) -> dict[str, object]:
    patterns = [str(item) for item in token.get("patterns", [])] if isinstance(token.get("patterns"), list) else []
    actions = [PATTERN_ACTIONS[item] for item in patterns if item in PATTERN_ACTIONS]
    if not actions and token.get("source") == "uia":
        metadata = token.get("metadata") if isinstance(token.get("metadata"), dict) else {}
        meta_patterns = metadata.get("patterns") if isinstance(metadata, dict) else None
        if isinstance(meta_patterns, list):
            patterns = [str(item) for item in meta_patterns]
            actions = [PATTERN_ACTIONS[item] for item in patterns if item in PATTERN_ACTIONS]
    background_supported = bool(actions)
    foreground_actions = ["click"] if token.get("clickable") else []
    return {
        "patterns": patterns,
        "actions": actions + [item for item in foreground_actions if item not in actions],
        "background_supported": background_supported,
        "requires_foreground": bool(foreground_actions and not background_supported),
        "backend": "uia" if background_supported else ("foreground" if foreground_actions else "none"),
    }


def foreground_blocked_payload(command: str, args: dict[str, object], backend: str) -> dict[str, object]:
    return {
        "ok": False,
        "error": "Foreground action blocked; pass --allow-foreground to use global mouse/keyboard/focus actions",
        "command": command,
        "args": args,
        "mode": "foreground",
        "backend": backend,
        "background_supported": False,
        "requires_foreground": True,
        "allow_foreground": False,
    }


def unsupported_background_payload(action: str, token: dict[str, object] | None, reason: str) -> dict[str, object]:
    backend = BACKGROUND_ACTION_BACKENDS.get(action, f"uia.{action}")
    return {
        "ok": False,
        "error": reason,
        "reason": reason,
        "failure_kind": "requires_foreground",
        "action": action,
        "mode": "background",
        "backend": backend,
        "background_supported": False,
        "requires_foreground": True,
        "token": token,
    }


def target_window_for_token(token: dict[str, object]) -> dict[str, object] | None:
    metadata = token.get("metadata") if isinstance(token.get("metadata"), dict) else {}
    hwnd = metadata.get("window_hwnd") or metadata.get("hwnd")
    if not hwnd:
        return None
    from . import windows

    info = windows.find_window_by_hwnd(int(hwnd))
    return None if info is None else info.as_dict()


def capture_after_window(target_window: dict[str, object] | None, enabled: bool, backend: str = "auto", allow_fallback: bool = True) -> dict[str, object] | None:
    if not enabled:
        return None
    try:
        from . import screen
        from .paths import runs_dir

        if isinstance(target_window, dict) and target_window.get("hwnd"):
            return screen.screenshot_window(runs_dir() / "after.bmp", int(target_window["hwnd"]), backend=backend, allow_fallback=allow_fallback)
        return screen.screenshot(runs_dir() / "after.bmp")
    except Exception as exc:
        return {"ok": False, "backend": backend, "error": str(exc), "exception": type(exc).__name__}


def background_action_payload(action: str, token: dict[str, object], dry_run: bool = True, value: str | None = None, amount: int | None = None) -> dict[str, object]:
    required = {
        "invoke": "InvokePattern",
        "set_value": "ValuePattern",
        "select": "SelectionItemPattern",
        "scroll": "ScrollPattern",
    }.get(action)
    patterns = token.get("patterns") if isinstance(token.get("patterns"), list) else []
    if required and required not in patterns:
        return unsupported_background_payload(action, token, f"Token does not expose {required}; foreground action is required")
    payload: dict[str, object] = {
        "ok": True,
        "action": action,
        "mode": "background",
        "backend": BACKGROUND_ACTION_BACKENDS.get(action, f"uia.{action}"),
        "background_supported": True,
        "requires_foreground": False,
        "dry_run": dry_run,
        "token": token,
    }
    if value is not None:
        payload["value_length"] = len(value)
    if amount is not None:
        payload["amount"] = amount
    if dry_run:
        return payload
    return _perform_uia_action(action, token, value=value, amount=amount)


def _perform_uia_action(action: str, token: dict[str, object], value: str | None = None, amount: int | None = None) -> dict[str, object]:
    try:
        control = _resolve_control(token)
    except Exception as exc:  # pragma: no cover - dependency/environment dependent
        return unsupported_background_payload(action, token, f"Unable to resolve UIA control: {exc}")
    try:
        if action == "invoke":
            if hasattr(control, "invoke"):
                control.invoke()
            else:
                control.iface_invoke.Invoke()
        elif action == "set_value":
            if value is None:
                return unsupported_background_payload(action, token, "set-token-text requires a value")
            if hasattr(control, "set_edit_text"):
                control.set_edit_text(value)
            else:
                control.iface_value.SetValue(value)
        elif action == "select":
            if hasattr(control, "select"):
                control.select()
            else:
                control.iface_selection_item.Select()
        elif action == "scroll":
            delta = int(amount or 0)
            if hasattr(control, "scroll"):
                control.scroll(delta)
            else:
                control.iface_scroll.Scroll(0, delta)
        else:
            return unsupported_background_payload(action, token, f"Unsupported background action: {action}")
    except Exception as exc:  # pragma: no cover - dependency/environment dependent
        return unsupported_background_payload(action, token, f"UIA {action} failed: {exc}")
    payload = background_action_payload(action, token, dry_run=True, value=value, amount=amount)
    payload["dry_run"] = False
    return payload


def _resolve_control(token: dict[str, object]):
    from pywinauto import Desktop

    metadata = token.get("metadata") if isinstance(token.get("metadata"), dict) else {}
    hwnd = metadata.get("window_hwnd") or metadata.get("hwnd")
    if not hwnd:
        raise RuntimeError("token metadata has no window_hwnd")
    window = Desktop(backend="uia").window(handle=int(hwnd))
    root = window.wrapper_object()
    wanted = _control_match_key(token)
    controls = [root]
    try:
        controls.extend(root.descendants())
    except Exception:
        pass
    for control in controls:
        if _control_match_key(_control_token_like(control)) == wanted:
            return control
    raise RuntimeError("matching UIA control not found")


def _control_token_like(control) -> dict[str, object]:
    rect = None
    try:
        value = control.rectangle()
        rect = {"left": value.left, "top": value.top, "right": value.right, "bottom": value.bottom, "width": value.width(), "height": value.height()}
    except Exception:
        pass
    metadata = {
        "automation_id": _safe(lambda: control.element_info.automation_id),
        "class_name": _safe(lambda: control.element_info.class_name),
    }
    return {
        "type": _safe(lambda: control.friendly_class_name()),
        "name": _safe(control.window_text),
        "text": _safe(control.window_text),
        "rect": rect,
        "metadata": metadata,
    }


def _control_match_key(token: dict[str, object]) -> tuple[object, ...]:
    metadata = token.get("metadata") if isinstance(token.get("metadata"), dict) else {}
    rect = token.get("rect") if isinstance(token.get("rect"), dict) else {}
    return (
        str(token.get("type") or "").casefold(),
        str(token.get("name") or token.get("text") or "").casefold(),
        str(metadata.get("automation_id") or "").casefold(),
        str(metadata.get("class_name") or "").casefold(),
        int(rect.get("left", 0)) if isinstance(rect, dict) else 0,
        int(rect.get("top", 0)) if isinstance(rect, dict) else 0,
    )


def _safe(callback):
    try:
        return callback()
    except Exception:
        return None
