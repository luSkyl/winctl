from __future__ import annotations

import sys
from typing import Any

from . import clipboard as clipboard_ctl
from . import input as input_ctl
from . import safety, screen, tokens, windows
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


def observe() -> dict[str, Any]:
    shot = screen.screenshot(runs_dir() / "mcp-observe.bmp")
    return {"screenshot": shot, "screen": screen.screen_info(), "active_window": windows.active_window_json()}


def tokenize(compact: bool = True, active_window_only: bool = False) -> dict[str, Any]:
    return tokens.tokenize(compact=compact, active_window_only=active_window_only)


def list_tokens(compact: bool = True, clickable: bool = False, text: str | None = None) -> dict[str, Any]:
    data = tokens.load_tokens()
    matches = tokens.filter_tokens(data, clickable=clickable, text=text)
    return {"tokens": tokens.compact_tokens(matches) if compact else matches, "count": len(matches)}


def click_token(
    token_id: int | None = None,
    text: str | None = None,
    expect_title: str | None = None,
    expect_process: str | None = None,
    first: bool = False,
    dry_run: bool = True,
) -> dict[str, Any]:
    data = tokens.load_tokens()
    token, candidates, selection_error = tokens.select_token(data, token_id=token_id, text=text, clickable=True, first=first)
    if selection_error == "ambiguous":
        return {"ok": False, "error": "Token query matched multiple candidates", "candidates": candidates}
    if token is None:
        return {"ok": False, "error": "Token not found", "token_id": token_id, "text": text}
    center = tokens.validate_clickable_token(token)
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return {"ok": False, "error": guard.get("error"), "guard": guard, "token": token}
    if not dry_run:
        input_ctl.click(center["x"], center["y"])
    return {"ok": True, "dry_run": dry_run, "token": token, "guard": guard, "center": center}


def paste_text(text: str, expect_title: str | None = None, expect_process: str | None = None, dry_run: bool = True) -> dict[str, Any]:
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return {"ok": False, "error": guard.get("error"), "guard": guard}
    if not dry_run:
        clipboard_ctl.paste_text(text)
    return {"ok": True, "dry_run": dry_run, "text_length": len(text), "guard": guard}


def type_text(text: str, expect_title: str | None = None, expect_process: str | None = None, dry_run: bool = True) -> dict[str, Any]:
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return {"ok": False, "error": guard.get("error"), "guard": guard}
    if not dry_run:
        input_ctl.type_text(text)
    return {"ok": True, "dry_run": dry_run, "text_length": len(text), "guard": guard}


def hotkey(keys: list[str], expect_title: str | None = None, expect_process: str | None = None, dry_run: bool = True) -> dict[str, Any]:
    guard = safety.check_active_window(expect_title, expect_process)
    if (expect_title or expect_process) and not guard.get("passed"):
        return {"ok": False, "error": guard.get("error"), "guard": guard}
    if not dry_run:
        input_ctl.hotkey(keys)
    return {"ok": True, "dry_run": dry_run, "keys": keys, "guard": guard}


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

