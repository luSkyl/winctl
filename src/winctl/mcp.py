from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from . import clipboard as clipboard_ctl
from . import input as input_ctl
from . import background, compat, logs, safety, screen, tokens, windows
from .paths import runs_dir

INSTALL_HINT = "MCP support requires the MCP Python SDK. Install with: python -m pip install mcp"


class MCPUnavailable(RuntimeError):
    pass


def _require_mcp():
    try:
        from mcp.server.fastmcp import FastMCP
    except Exception as exc:
        raise MCPUnavailable(INSTALL_HINT) from exc
    return FastMCP


def _tokens_path(tokens_path: str | None = None) -> Path | None:
    return Path(tokens_path).expanduser() if tokens_path else None


def _with_trace(command: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {"ok": True, **logs.trace_context(command), **payload}


def _guard_error(command: str, guard: dict[str, object], payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"ok": False, **logs.trace_context(command), "error": guard.get("error"), "guard": guard, **(payload or {})}


def observe() -> dict[str, Any]:
    shot = screen.screenshot(runs_dir() / "mcp-observe.bmp")
    return {"screenshot": shot, "screen": screen.screen_info(), "active_window": windows.active_window_json()}


def tokenize(
    compact: bool = True,
    active_window_only: bool = False,
    include_uia: bool = True,
    include_ocr: bool = True,
    dedupe: bool = True,
    background_mode: bool = False,
    title: str | None = None,
    hwnd: int | None = None,
    exact: bool = False,
    capture_backend: str = "auto",
    allow_capture_fallback: bool = True,
) -> dict[str, Any]:
    return tokens.tokenize(
        compact=compact,
        active_window_only=active_window_only,
        include_uia=include_uia,
        include_ocr=include_ocr,
        dedupe=dedupe,
        background_mode=background_mode,
        title=title,
        hwnd=hwnd,
        exact=exact,
        capture_backend=capture_backend,
        allow_capture_fallback=allow_capture_fallback,
    )


def compat_window(
    title: str | None = None,
    hwnd: int | None = None,
    exact: bool = False,
    capture_backend: str = "auto",
    allow_fallback: bool = True,
    include_screenshot: bool = True,
    max_depth: int = 5,
) -> dict[str, Any]:
    return compat.window_report(
        hwnd=hwnd,
        title=title,
        exact=exact,
        capture_backend=capture_backend,
        allow_fallback=allow_fallback,
        include_screenshot=include_screenshot,
        max_depth=max(0, max_depth),
    )


def list_tokens(
    tokens_path: str | None = None,
    compact: bool = True,
    clickable: bool = False,
    source: str | None = None,
    type: str | None = None,
    text: str | None = None,
    name: str | None = None,
    case_sensitive: bool = False,
    match_mode: str = "contains",
    min_confidence: float | None = None,
    limit: int | None = None,
    sort: str = "position",
) -> dict[str, Any]:
    path = _tokens_path(tokens_path)
    data = tokens.load_tokens(path) if path else tokens.load_tokens()
    matches = tokens.filter_tokens(
        data,
        clickable=clickable,
        source=source,
        token_type=type,
        text=text,
        name=name,
        case_sensitive=case_sensitive,
        match_mode=match_mode,
        min_confidence=min_confidence,
        limit=limit,
        sort=sort,
    )
    return {"tokens": tokens.compact_tokens(matches) if compact else matches, "count": len(matches), "tokens_path": str(path or tokens.default_tokens_path())}


def resolve_token(
    id: int | None = None,
    token_id: int | None = None,
    key: str | None = None,
    text: str | None = None,
    name: str | None = None,
    source: str | None = None,
    type: str | None = None,
    tokens_path: str | None = None,
    clickable: bool = False,
    first: bool = False,
    case_sensitive: bool = False,
    match_mode: str = "contains",
    min_confidence: float | None = None,
    sort: str = "position",
    compact: bool = True,
) -> dict[str, Any]:
    path = _tokens_path(tokens_path)
    data = tokens.load_tokens(path) if path else tokens.load_tokens()
    selected_id = token_id if token_id is not None else id
    token, candidates, selection_error = tokens.select_token(
        data,
        token_id=selected_id,
        key=key,
        text=text,
        name=name,
        source=source,
        token_type=type,
        clickable=clickable,
        first=first,
        case_sensitive=case_sensitive,
        match_mode=match_mode,
        min_confidence=min_confidence,
        sort=sort,
    )
    output_token = tokens.compact_tokens([token])[0] if compact and token else token
    output_candidates = tokens.compact_tokens(candidates) if compact else candidates
    return {
        "resolved": token is not None and selection_error is None,
        "token": output_token,
        "candidates": output_candidates,
        "count": len(candidates),
        "selection_error": selection_error,
        "tokens_path": str(path or tokens.default_tokens_path()),
    }


def click_token(
    id: int | None = None,
    token_id: int | None = None,
    key: str | None = None,
    text: str | None = None,
    name: str | None = None,
    source: str | None = None,
    type: str | None = None,
    tokens_path: str | None = None,
    expect_title: str | None = None,
    expect_process: str | None = None,
    first: bool = False,
    case_sensitive: bool = False,
    match_mode: str = "contains",
    min_confidence: float | None = None,
    sort: str = "position",
    dry_run: bool = True,
    background_only: bool = True,
    allow_foreground: bool = False,
) -> dict[str, Any]:
    path = _tokens_path(tokens_path)
    data = tokens.load_tokens(path) if path else tokens.load_tokens()
    selected_id = token_id if token_id is not None else id
    token, candidates, selection_error = tokens.select_token(
        data,
        token_id=selected_id,
        key=key,
        text=text,
        name=name,
        source=source,
        token_type=type,
        clickable=True,
        first=first,
        case_sensitive=case_sensitive,
        match_mode=match_mode,
        min_confidence=min_confidence,
        sort=sort,
    )
    if selection_error == "ambiguous":
        return {"ok": False, **logs.trace_context("click_token"), "error": "Token query matched multiple candidates", "candidates": candidates, "count": len(candidates)}
    if token is None:
        return {"ok": False, **logs.trace_context("click_token"), "error": "Token not found", "token_id": selected_id, "key": key, "text": text, "name": name}
    center = tokens.validate_clickable_token(token)
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return _guard_error("click_token", guard, {"token": token})
    if not dry_run and not allow_foreground:
        return {**logs.trace_context("click_token"), **background.foreground_blocked_payload("click-token", {"token_id": token.get("id"), "text": text}, "foreground.click"), "token": token, "guard": guard, "target_window": guard.get("checked_window"), "background_only": background_only}
    payload = _with_trace("click_token", {"dry_run": dry_run, "mode": "foreground", "backend": "foreground.click", "background_supported": False, "requires_foreground": True, "background_only": background_only, "allow_foreground": allow_foreground, "token": token, "guard": guard, "target_window": guard.get("checked_window"), "center": center})
    action_args = {"token_id": token.get("id"), "key": token.get("key") or key, "text": text, "name": name, "source": source, "type": type, "x": center["x"], "y": center["y"], "tokens_path": str(path or tokens.default_tokens_path())}
    if not dry_run:
        input_ctl.click(center["x"], center["y"])
        logs.log_action("click-token", action_args, payload)
    return payload


def paste_text(text: str, expect_title: str | None = None, expect_process: str | None = None, dry_run: bool = True, background_only: bool = True, allow_foreground: bool = False) -> dict[str, Any]:
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return _guard_error("paste_text", guard)
    if not dry_run and not allow_foreground:
        return {**logs.trace_context("paste_text"), **background.foreground_blocked_payload("paste", {"text_length": len(text)}, "foreground.paste"), "guard": guard, "target_window": guard.get("checked_window"), "background_only": background_only}
    payload = _with_trace("paste_text", {"dry_run": dry_run, "mode": "foreground", "backend": "foreground.paste", "background_supported": False, "requires_foreground": True, "background_only": background_only, "allow_foreground": allow_foreground, "text_length": len(text), "guard": guard, "target_window": guard.get("checked_window")})
    if not dry_run:
        clipboard_ctl.paste_text(text)
        logs.log_action("paste", {"text_length": len(text)}, payload)
    return payload


def type_text(text: str, expect_title: str | None = None, expect_process: str | None = None, dry_run: bool = True, background_only: bool = True, allow_foreground: bool = False) -> dict[str, Any]:
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return _guard_error("type_text", guard)
    if not dry_run and not allow_foreground:
        return {**logs.trace_context("type_text"), **background.foreground_blocked_payload("type", {"text_length": len(text)}, "foreground.type"), "guard": guard, "target_window": guard.get("checked_window"), "background_only": background_only}
    payload = _with_trace("type_text", {"dry_run": dry_run, "mode": "foreground", "backend": "foreground.type", "background_supported": False, "requires_foreground": True, "background_only": background_only, "allow_foreground": allow_foreground, "text_length": len(text), "guard": guard, "target_window": guard.get("checked_window")})
    if not dry_run:
        input_ctl.type_text(text)
        logs.log_action("type", {"text_length": len(text)}, payload)
    return payload


def hotkey(keys: list[str], expect_title: str | None = None, expect_process: str | None = None, dry_run: bool = True, background_only: bool = True, allow_foreground: bool = False) -> dict[str, Any]:
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return _guard_error("hotkey", guard)
    if not dry_run and not allow_foreground:
        return {**logs.trace_context("hotkey"), **background.foreground_blocked_payload("hotkey", {"keys": keys}, "foreground.hotkey"), "guard": guard, "target_window": guard.get("checked_window"), "background_only": background_only}
    payload = _with_trace("hotkey", {"dry_run": dry_run, "mode": "foreground", "backend": "foreground.hotkey", "background_supported": False, "requires_foreground": True, "background_only": background_only, "allow_foreground": allow_foreground, "keys": keys, "guard": guard, "target_window": guard.get("checked_window")})
    if not dry_run:
        input_ctl.hotkey(keys)
        logs.log_action("hotkey", {"keys": keys}, payload)
    return payload


def _token_for_background_action(
    action: str,
    id: int | None = None,
    token_id: int | None = None,
    key: str | None = None,
    text: str | None = None,
    name: str | None = None,
    source: str | None = None,
    type: str | None = None,
    tokens_path: str | None = None,
    first: bool = False,
    case_sensitive: bool = False,
    match_mode: str = "contains",
    min_confidence: float | None = None,
    sort: str = "position",
) -> tuple[dict[str, object] | None, list[dict[str, object]], str | None, Path | None]:
    path = _tokens_path(tokens_path)
    data = tokens.load_tokens(path) if path else tokens.load_tokens()
    selected_id = token_id if token_id is not None else id
    token, candidates, selection_error = tokens.select_token(
        data,
        token_id=selected_id,
        key=key,
        text=text,
        name=name,
        source=source,
        token_type=type,
        clickable=False,
        first=first,
        case_sensitive=case_sensitive,
        match_mode=match_mode,
        min_confidence=min_confidence,
        sort=sort,
    )
    return token, candidates, selection_error, path


def _background_token_tool(
    action: str,
    dry_run: bool,
    value: str | None = None,
    amount: int | None = None,
    background_only: bool = True,
    allow_foreground: bool = False,
    expect_title: str | None = None,
    expect_process: str | None = None,
    after: bool = False,
    after_backend: str = "auto",
    allow_after_fallback: bool = True,
    **query: Any,
) -> dict[str, Any]:
    token, candidates, selection_error, path = _token_for_background_action(action, **query)
    if selection_error == "ambiguous":
        return {"ok": False, **logs.trace_context(action), "error": "Token query matched multiple candidates", "candidates": candidates, "count": len(candidates), "mode": "background"}
    if token is None:
        return {"ok": False, **logs.trace_context(action), "error": "Token not found", "mode": "background"}
    target_window = background.target_window_for_token(token)
    guard = safety.check_window(target_window, expect_title=expect_title, expect_process=expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return {
            "ok": False,
            **logs.trace_context(action),
            "error": guard.get("error") or "Target window guard failed",
            "action": action,
            "mode": "background",
            "backend": background.BACKGROUND_ACTION_BACKENDS.get(action, f"uia.{action}"),
            "background_supported": bool(token.get("background_supported")),
            "requires_foreground": bool(token.get("requires_foreground")),
            "dry_run": dry_run,
            "token": token,
            "guard": guard,
            "target_window": target_window,
            "tokens_path": str(path or tokens.default_tokens_path()),
            "background_only": background_only,
            "allow_foreground": allow_foreground,
        }
    result = background.background_action_payload(action, token, dry_run=dry_run, value=value, amount=amount)
    after_payload = background.capture_after_window(target_window, bool(after and not dry_run and result.get("ok")), backend=after_backend, allow_fallback=allow_after_fallback)
    return {**logs.trace_context(action), **result, "guard": guard, "target_window": target_window, "tokens_path": str(path or tokens.default_tokens_path()), "background_only": background_only, "allow_foreground": allow_foreground, "after": after_payload}


def invoke_token(
    id: int | None = None,
    token_id: int | None = None,
    key: str | None = None,
    text: str | None = None,
    name: str | None = None,
    source: str | None = None,
    type: str | None = None,
    tokens_path: str | None = None,
    first: bool = False,
    case_sensitive: bool = False,
    match_mode: str = "contains",
    min_confidence: float | None = None,
    sort: str = "position",
    dry_run: bool = True,
    background_only: bool = True,
    allow_foreground: bool = False,
    expect_title: str | None = None,
    expect_process: str | None = None,
    after: bool = False,
    after_backend: str = "auto",
    allow_after_fallback: bool = True,
) -> dict[str, Any]:
    return _background_token_tool(
        "invoke",
        dry_run=dry_run,
        background_only=background_only,
        allow_foreground=allow_foreground,
        expect_title=expect_title,
        expect_process=expect_process,
        after=after,
        after_backend=after_backend,
        allow_after_fallback=allow_after_fallback,
        id=id,
        token_id=token_id,
        key=key,
        text=text,
        name=name,
        source=source,
        type=type,
        tokens_path=tokens_path,
        first=first,
        case_sensitive=case_sensitive,
        match_mode=match_mode,
        min_confidence=min_confidence,
        sort=sort,
    )


def set_token_text(
    value: str,
    id: int | None = None,
    token_id: int | None = None,
    key: str | None = None,
    text: str | None = None,
    name: str | None = None,
    source: str | None = None,
    type: str | None = None,
    tokens_path: str | None = None,
    first: bool = False,
    case_sensitive: bool = False,
    match_mode: str = "contains",
    min_confidence: float | None = None,
    sort: str = "position",
    dry_run: bool = True,
    background_only: bool = True,
    allow_foreground: bool = False,
    expect_title: str | None = None,
    expect_process: str | None = None,
    after: bool = False,
    after_backend: str = "auto",
    allow_after_fallback: bool = True,
) -> dict[str, Any]:
    return _background_token_tool(
        "set_value",
        dry_run=dry_run,
        value=value,
        background_only=background_only,
        allow_foreground=allow_foreground,
        expect_title=expect_title,
        expect_process=expect_process,
        after=after,
        after_backend=after_backend,
        allow_after_fallback=allow_after_fallback,
        id=id,
        token_id=token_id,
        key=key,
        text=text,
        name=name,
        source=source,
        type=type,
        tokens_path=tokens_path,
        first=first,
        case_sensitive=case_sensitive,
        match_mode=match_mode,
        min_confidence=min_confidence,
        sort=sort,
    )


def select_token(
    id: int | None = None,
    token_id: int | None = None,
    key: str | None = None,
    text: str | None = None,
    name: str | None = None,
    source: str | None = None,
    type: str | None = None,
    tokens_path: str | None = None,
    first: bool = False,
    case_sensitive: bool = False,
    match_mode: str = "contains",
    min_confidence: float | None = None,
    sort: str = "position",
    dry_run: bool = True,
    background_only: bool = True,
    allow_foreground: bool = False,
    expect_title: str | None = None,
    expect_process: str | None = None,
    after: bool = False,
    after_backend: str = "auto",
    allow_after_fallback: bool = True,
) -> dict[str, Any]:
    return _background_token_tool(
        "select",
        dry_run=dry_run,
        background_only=background_only,
        allow_foreground=allow_foreground,
        expect_title=expect_title,
        expect_process=expect_process,
        after=after,
        after_backend=after_backend,
        allow_after_fallback=allow_after_fallback,
        id=id,
        token_id=token_id,
        key=key,
        text=text,
        name=name,
        source=source,
        type=type,
        tokens_path=tokens_path,
        first=first,
        case_sensitive=case_sensitive,
        match_mode=match_mode,
        min_confidence=min_confidence,
        sort=sort,
    )


def scroll_token(
    amount: int = 0,
    id: int | None = None,
    token_id: int | None = None,
    key: str | None = None,
    text: str | None = None,
    name: str | None = None,
    source: str | None = None,
    type: str | None = None,
    tokens_path: str | None = None,
    first: bool = False,
    case_sensitive: bool = False,
    match_mode: str = "contains",
    min_confidence: float | None = None,
    sort: str = "position",
    dry_run: bool = True,
    background_only: bool = True,
    allow_foreground: bool = False,
    expect_title: str | None = None,
    expect_process: str | None = None,
    after: bool = False,
    after_backend: str = "auto",
    allow_after_fallback: bool = True,
) -> dict[str, Any]:
    return _background_token_tool(
        "scroll",
        dry_run=dry_run,
        amount=amount,
        background_only=background_only,
        allow_foreground=allow_foreground,
        expect_title=expect_title,
        expect_process=expect_process,
        after=after,
        after_backend=after_backend,
        allow_after_fallback=allow_after_fallback,
        id=id,
        token_id=token_id,
        key=key,
        text=text,
        name=name,
        source=source,
        type=type,
        tokens_path=tokens_path,
        first=first,
        case_sensitive=case_sensitive,
        match_mode=match_mode,
        min_confidence=min_confidence,
        sort=sort,
    )


def wait_window(title: str, timeout: float = 10.0) -> dict[str, Any]:
    info = windows.wait_for_window(title, timeout=timeout)
    return {"query": title, "match": None if info is None else info.as_dict(), "timeout": timeout}


def wait_token(text: str, timeout: float = 10.0) -> dict[str, Any]:
    return tokens.wait_for_token(text, timeout=timeout)


def create_server():
    FastMCP = _require_mcp()
    server = FastMCP("winctl")

    server.tool()(observe)
    server.tool()(tokenize)
    server.tool()(compat_window)
    server.tool(name="tokens")(list_tokens)
    server.tool()(resolve_token)
    server.tool()(click_token)
    server.tool()(invoke_token)
    server.tool()(set_token_text)
    server.tool()(select_token)
    server.tool()(scroll_token)
    server.tool()(paste_text)
    server.tool()(type_text)
    server.tool()(hotkey)
    server.tool()(wait_window)
    server.tool()(wait_token)
    return server


def main() -> int:
    try:
        server = create_server()
    except MCPUnavailable as exc:
        print(str(exc), file=sys.stderr)
        return 2
    server.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
