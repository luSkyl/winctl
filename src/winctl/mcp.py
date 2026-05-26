from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from . import clipboard as clipboard_ctl
from . import input as input_ctl
from . import logs, safety, screen, tokens, windows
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


def tokenize(compact: bool = True, active_window_only: bool = False, include_uia: bool = True, include_ocr: bool = True, dedupe: bool = True) -> dict[str, Any]:
    return tokens.tokenize(compact=compact, active_window_only=active_window_only, include_uia=include_uia, include_ocr=include_ocr, dedupe=dedupe)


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
    payload = _with_trace("click_token", {"dry_run": dry_run, "token": token, "guard": guard, "target_window": guard.get("checked_window"), "center": center})
    action_args = {"token_id": token.get("id"), "key": token.get("key") or key, "text": text, "name": name, "source": source, "type": type, "x": center["x"], "y": center["y"], "tokens_path": str(path or tokens.default_tokens_path())}
    if not dry_run:
        input_ctl.click(center["x"], center["y"])
        logs.log_action("click-token", action_args, payload)
    return payload


def paste_text(text: str, expect_title: str | None = None, expect_process: str | None = None, dry_run: bool = True) -> dict[str, Any]:
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return _guard_error("paste_text", guard)
    payload = _with_trace("paste_text", {"dry_run": dry_run, "text_length": len(text), "guard": guard, "target_window": guard.get("checked_window")})
    if not dry_run:
        clipboard_ctl.paste_text(text)
        logs.log_action("paste", {"text_length": len(text)}, payload)
    return payload


def type_text(text: str, expect_title: str | None = None, expect_process: str | None = None, dry_run: bool = True) -> dict[str, Any]:
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return _guard_error("type_text", guard)
    payload = _with_trace("type_text", {"dry_run": dry_run, "text_length": len(text), "guard": guard, "target_window": guard.get("checked_window")})
    if not dry_run:
        input_ctl.type_text(text)
        logs.log_action("type", {"text_length": len(text)}, payload)
    return payload


def hotkey(keys: list[str], expect_title: str | None = None, expect_process: str | None = None, dry_run: bool = True) -> dict[str, Any]:
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return _guard_error("hotkey", guard)
    payload = _with_trace("hotkey", {"dry_run": dry_run, "keys": keys, "guard": guard, "target_window": guard.get("checked_window")})
    if not dry_run:
        input_ctl.hotkey(keys)
        logs.log_action("hotkey", {"keys": keys}, payload)
    return payload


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
    server.tool(name="tokens")(list_tokens)
    server.tool()(resolve_token)
    server.tool()(click_token)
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
