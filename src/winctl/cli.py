from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any

from . import __version__
from . import clipboard as clipboard_ctl
from . import input as input_ctl
from . import background, compat, logs, ocr, safety, screen, tokens, trace, windows
from .inspect import inspect_active_window, inspect_window
from .jsonutil import error, ok, print_json
from .paths import resolve_output_path, runs_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="winctl", description="Windows DesktopCtl-like CLI")
    parser.add_argument("--version", action="version", version=f"winctl {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    observe = subparsers.add_parser("observe", help="Capture screen and return context JSON")
    observe.add_argument("--output", "-o", default=None, help="Screenshot output path")
    observe.add_argument("--after", action="store_true", help="Accepted for symmetry; no-op for observe")

    observe_window = subparsers.add_parser("observe-window", help="Capture a specific window without focusing it")
    observe_window.add_argument("--title", default=None)
    observe_window.add_argument("--hwnd", type=int, default=None)
    observe_window.add_argument("--exact", action="store_true")
    observe_window.add_argument("--background", action="store_true", default=True)
    observe_window.add_argument("--capture-backend", choices=screen.WINDOW_CAPTURE_BACKENDS, default="auto")
    observe_window.add_argument("--no-fallback", action="store_true", help="Do not fall back from PrintWindow to BitBlt")
    observe_window.add_argument("--output", "-o", default=None)

    screenshot = subparsers.add_parser("screenshot", help="Capture screenshot")
    screenshot.add_argument("output", nargs="?", default=None, help="Screenshot output path")

    subparsers.add_parser("screen", help="Return virtual screen information")
    subparsers.add_parser("active-window", help="Return current active window")

    windows_parser = subparsers.add_parser("windows", help="List visible windows")
    windows_parser.add_argument("--include-empty-titles", action="store_true")

    focus = subparsers.add_parser("focus", help="Focus a visible window by title")
    focus.add_argument("--title", required=True)
    focus.add_argument("--exact", action="store_true")
    focus.add_argument("--dry-run", action="store_true")
    focus.add_argument("--allow-foreground", action="store_true", help="Allow focusing a foreground window")

    launch = subparsers.add_parser("launch", help="Launch an app or command")
    launch.add_argument("launch_command", nargs="+")
    launch.add_argument("--dry-run", action="store_true")
    launch.add_argument("--wait-title", default=None, help="Wait for a window title after launch")
    launch.add_argument("--focus", action="store_true", help="Focus the waited window")
    launch.add_argument("--timeout", type=float, default=10.0)
    launch.add_argument("--allow-foreground", action="store_true", help="Allow --focus to foreground the launched window")

    click = subparsers.add_parser("click", help="Click screen coordinates")
    click.add_argument("x", type=int)
    click.add_argument("y", type=int)
    click.add_argument("--button", choices=["left", "right", "middle"], default="left")
    click.add_argument("--clicks", type=int, default=1)
    add_action_options(click)

    move = subparsers.add_parser("move", help="Move mouse cursor")
    move.add_argument("x", type=int)
    move.add_argument("y", type=int)
    add_action_options(move)

    type_parser = subparsers.add_parser("type", help="Type short text using keyboard input")
    type_parser.add_argument("text")
    type_parser.add_argument("--interval", type=float, default=0.0)
    add_action_options(type_parser)

    paste = subparsers.add_parser("paste", help="Paste text through clipboard")
    paste.add_argument("text")
    add_action_options(paste)

    hotkey = subparsers.add_parser("hotkey", help="Press a key combination")
    hotkey.add_argument("keys", nargs="+")
    add_action_options(hotkey)

    key = subparsers.add_parser("key", help="Press a single key")
    key.add_argument("key")
    add_action_options(key)

    scroll = subparsers.add_parser("scroll", help="Scroll mouse wheel")
    scroll.add_argument("amount", type=int)
    add_action_options(scroll)

    wait = subparsers.add_parser("wait", help="Sleep for a number of seconds")
    wait.add_argument("seconds", type=float)

    ocr_parser = subparsers.add_parser("ocr", help="OCR current screen or image")
    ocr_parser.add_argument("--image", default=None)

    find_text = subparsers.add_parser("find-text", help="Find text with OCR")
    find_text.add_argument("text")
    find_text.add_argument("--image", default=None)
    find_text.add_argument("--case-sensitive", action="store_true")

    click_text = subparsers.add_parser("click-text", help="OCR and click first matching text")
    click_text.add_argument("text")
    click_text.add_argument("--image", default=None)
    click_text.add_argument("--case-sensitive", action="store_true")
    add_action_options(click_text)

    inspect = subparsers.add_parser("inspect", help="Inspect active window UI Automation tree")
    inspect.add_argument("--max-depth", type=int, default=3)

    inspect_window_parser = subparsers.add_parser("inspect-window", help="Inspect a specific window UI Automation tree without focusing it")
    inspect_window_parser.add_argument("--title", default=None)
    inspect_window_parser.add_argument("--hwnd", type=int, default=None)
    inspect_window_parser.add_argument("--exact", action="store_true")
    inspect_window_parser.add_argument("--max-depth", type=int, default=3)

    tokenize = subparsers.add_parser("tokenize", help="Capture screen and emit clickable UI tokens")
    tokenize.add_argument("--output", default=None, help="Token JSON output path, defaults to runs/tokens.json")
    tokenize.add_argument("--no-uia", action="store_true", help="Skip UI Automation tokens")
    tokenize.add_argument("--no-ocr", action="store_true", help="Skip OCR tokens")
    tokenize.add_argument("--compact", action="store_true", help="Return compact token objects")
    tokenize.add_argument("--active-window-only", action="store_true", help="Capture/OCR only the active window")
    tokenize.add_argument("--background", action="store_true", help="Tokenize a target window without focusing it")
    tokenize.add_argument("--title", default=None, help="Target window title for background tokenization")
    tokenize.add_argument("--hwnd", type=int, default=None, help="Target window handle for background tokenization")
    tokenize.add_argument("--exact", action="store_true", help="Use exact title matching for --title")
    tokenize.add_argument("--capture-backend", choices=screen.WINDOW_CAPTURE_BACKENDS, default="auto", help="Window capture backend for background tokenization")
    tokenize.add_argument("--no-capture-fallback", action="store_true", help="Do not fall back from PrintWindow to BitBlt")
    tokenize.add_argument("--dedupe", dest="dedupe", action="store_true", default=True, help="Deduplicate equivalent tokens; enabled by default")
    tokenize.add_argument("--no-dedupe", dest="dedupe", action="store_false", help="Keep raw duplicate tokens")

    tokens_parser = subparsers.add_parser("tokens", help="List tokens from the latest tokenize result")
    tokens_parser.add_argument("--tokens-path", default=None)
    tokens_parser.add_argument("--clickable", action="store_true")
    tokens_parser.add_argument("--source", choices=["active_window", "uia", "ocr"], default=None)
    tokens_parser.add_argument("--type", dest="token_type", default=None)
    tokens_parser.add_argument("--text", default=None)
    tokens_parser.add_argument("--name", default=None)
    tokens_parser.add_argument("--match", dest="match_mode", choices=tokens.MATCH_MODES, default="contains")
    tokens_parser.add_argument("--min-confidence", type=float, default=None)
    tokens_parser.add_argument("--limit", type=int, default=None)
    tokens_parser.add_argument("--sort", choices=tokens.TOKEN_SORTS, default="position")
    tokens_parser.add_argument("--compact", action="store_true")
    tokens_parser.add_argument("--case-sensitive", action="store_true")

    resolve_token = subparsers.add_parser("resolve-token", help="Resolve a token query without performing an action")
    resolve_token.add_argument("token_id", type=int, nargs="?")
    resolve_token.add_argument("--tokens-path", default=None)
    resolve_token.add_argument("--key", default=None)
    resolve_token.add_argument("--text", default=None)
    resolve_token.add_argument("--name", default=None)
    resolve_token.add_argument("--source", choices=["active_window", "uia", "ocr"], default=None)
    resolve_token.add_argument("--type", dest="token_type", default=None)
    resolve_token.add_argument("--clickable", action="store_true")
    resolve_token.add_argument("--first", action="store_true")
    resolve_token.add_argument("--case-sensitive", action="store_true")
    resolve_token.add_argument("--match", dest="match_mode", choices=tokens.MATCH_MODES, default="contains")
    resolve_token.add_argument("--min-confidence", type=float, default=None)
    resolve_token.add_argument("--sort", choices=tokens.TOKEN_SORTS, default="position")
    resolve_token.add_argument("--compact", action="store_true")

    click_token = subparsers.add_parser("click-token", help="Click a token from the latest tokenize result")
    click_token.add_argument("token_id", type=int, nargs="?")
    click_token.add_argument("--tokens-path", default=None)
    click_token.add_argument("--key", default=None)
    click_token.add_argument("--text", default=None)
    click_token.add_argument("--name", default=None)
    click_token.add_argument("--source", choices=["active_window", "uia", "ocr"], default=None)
    click_token.add_argument("--type", dest="token_type", default=None)
    click_token.add_argument("--first", action="store_true")
    click_token.add_argument("--case-sensitive", action="store_true")
    click_token.add_argument("--match", dest="match_mode", choices=tokens.MATCH_MODES, default="contains")
    click_token.add_argument("--min-confidence", type=float, default=None)
    click_token.add_argument("--sort", choices=tokens.TOKEN_SORTS, default="position")
    click_token.add_argument("--button", choices=["left", "right", "middle"], default="left")
    add_action_options(click_token)

    invoke_token = subparsers.add_parser("invoke-token", help="Invoke a token through UI Automation without mouse input")
    add_background_token_options(invoke_token)

    set_token_text = subparsers.add_parser("set-token-text", help="Set token text through UI Automation ValuePattern")
    add_background_token_options(set_token_text)
    set_token_text.add_argument("value")

    select_token = subparsers.add_parser("select-token", help="Select a token through UI Automation SelectionItemPattern")
    add_background_token_options(select_token)

    scroll_token = subparsers.add_parser("scroll-token", help="Scroll a token through UI Automation ScrollPattern")
    add_background_token_options(scroll_token)
    scroll_token.add_argument("--amount", type=int, default=0)

    compat_window = subparsers.add_parser("compat-window", help="Diagnose background observe/action support for a window")
    compat_window.add_argument("--title", default=None)
    compat_window.add_argument("--hwnd", type=int, default=None)
    compat_window.add_argument("--exact", action="store_true")
    compat_window.add_argument("--capture-backend", choices=screen.WINDOW_CAPTURE_BACKENDS, default="auto")
    compat_window.add_argument("--no-fallback", action="store_true")
    compat_window.add_argument("--no-screenshot", action="store_true")
    compat_window.add_argument("--max-depth", type=int, default=5)

    wait_window = subparsers.add_parser("wait-window", help="Wait for a visible window title")
    wait_window.add_argument("title")
    wait_window.add_argument("--timeout", type=float, default=10.0)
    wait_window.add_argument("--poll-interval", type=float, default=0.25)
    wait_window.add_argument("--exact", action="store_true")

    wait_text = subparsers.add_parser("wait-text", help="Wait for OCR text to appear")
    wait_text.add_argument("text")
    wait_text.add_argument("--timeout", type=float, default=10.0)
    wait_text.add_argument("--poll-interval", type=float, default=0.5)
    wait_text.add_argument("--case-sensitive", action="store_true")

    wait_token = subparsers.add_parser("wait-token", help="Wait for a token text/name to appear")
    wait_token.add_argument("text")
    wait_token.add_argument("--timeout", type=float, default=10.0)
    wait_token.add_argument("--poll-interval", type=float, default=0.5)
    wait_token.add_argument("--case-sensitive", action="store_true")

    trace_parser = subparsers.add_parser("trace", help="Read action trace logs")
    trace_subparsers = trace_parser.add_subparsers(dest="trace_command", required=True)
    trace_list = trace_subparsers.add_parser("list", help="Summarize trace log")
    trace_list.add_argument("--path", default=None)
    trace_show = trace_subparsers.add_parser("show", help="Show recent trace entries")
    trace_show.add_argument("--limit", type=int, default=20)
    trace_show.add_argument("--path", default=None)
    trace_export = trace_subparsers.add_parser("export", help="Export trace log as JSON")
    trace_export.add_argument("--output", default=None)
    trace_export.add_argument("--path", default=None)
    trace_doctor = trace_subparsers.add_parser("doctor", help="Audit action traces for safety gaps")
    trace_doctor.add_argument("--path", default=None)

    return parser


def add_action_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--after", action="store_true", help="Capture runs/after.bmp after action")
    parser.add_argument("--delay", type=float, default=safety.DEFAULT_DELAY_SECONDS)
    parser.add_argument("--expect-title", default=None, help="Abort unless active title contains this text")
    parser.add_argument("--expect-process", default=None, help="Abort unless active process matches or contains this text")
    parser.add_argument("--allow-foreground", action="store_true", help="Allow foreground mouse/keyboard/focus action")


def add_background_token_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("token_id", type=int, nargs="?")
    parser.add_argument("--tokens-path", default=None)
    parser.add_argument("--key", default=None)
    parser.add_argument("--text", default=None)
    parser.add_argument("--name", default=None)
    parser.add_argument("--source", choices=["active_window", "uia", "ocr"], default=None)
    parser.add_argument("--type", dest="token_type", default=None)
    parser.add_argument("--first", action="store_true")
    parser.add_argument("--case-sensitive", action="store_true")
    parser.add_argument("--match", dest="match_mode", choices=tokens.MATCH_MODES, default="contains")
    parser.add_argument("--min-confidence", type=float, default=None)
    parser.add_argument("--sort", choices=tokens.TOKEN_SORTS, default="position")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--after", action="store_true", help="Capture target window after a successful background action")
    parser.add_argument("--after-backend", choices=screen.WINDOW_CAPTURE_BACKENDS, default="auto")
    parser.add_argument("--no-after-fallback", action="store_true")
    parser.add_argument("--background-only", action="store_true", default=True)
    parser.add_argument("--allow-foreground", action="store_true")
    parser.add_argument("--expect-title", default=None)
    parser.add_argument("--expect-process", default=None)


def maybe_after(enabled: bool) -> dict[str, Any] | None:
    if not enabled:
        return None
    return screen.screenshot(runs_dir() / "after.bmp")


def verify_expected_window(args: argparse.Namespace) -> dict[str, object] | None:
    return safety.require_active_window(
        expect_title=getattr(args, "expect_title", None),
        expect_process=getattr(args, "expect_process", None),
    )


def guard_for_args(args: argparse.Namespace) -> dict[str, object]:
    return safety.check_active_window(
        expect_title=getattr(args, "expect_title", None),
        expect_process=getattr(args, "expect_process", None),
    )


def require_guard(args: argparse.Namespace) -> dict[str, object]:
    guard = guard_for_args(args)
    if (getattr(args, "expect_title", None) or getattr(args, "expect_process", None)) and not guard.get("passed"):
        raise RuntimeError(str(guard.get("error") or "Active window guard failed"))
    return guard


def action_context(mode: str = "foreground", backend: str | None = None, background_supported: bool = False, requires_foreground: bool = True, allow_foreground: bool = False) -> dict[str, object]:
    return {
        "mode": mode,
        "backend": backend or ("foreground" if mode == "foreground" else "uia"),
        "background_supported": background_supported,
        "requires_foreground": requires_foreground,
        "allow_foreground": allow_foreground,
    }


def traced_ok(trace_command: str, **payload: Any) -> dict[str, Any]:
    payload = {**action_context(), **payload}
    return ok(**logs.trace_context(trace_command), **payload)


def traced_dry_run(trace_command: str, action_args: dict[str, object], **payload: Any) -> dict[str, Any]:
    return traced_ok(trace_command, **payload, **safety.dry_run_payload(trace_command, action_args))


def traced_result(trace_command: str, payload: dict[str, object]) -> dict[str, object]:
    return {**logs.trace_context(trace_command), **payload}


def foreground_blocked(command: str, action_args: dict[str, object], backend: str, **payload: Any) -> dict[str, object]:
    return traced_result(command, {**background.foreground_blocked_payload(command, action_args, backend), **payload})


def target_window_for_token(token: dict[str, object]) -> dict[str, object] | None:
    return background.target_window_for_token(token)


def guard_for_window(args: argparse.Namespace, target_window: dict[str, object] | None) -> dict[str, object]:
    return safety.check_window(
        target_window,
        expect_title=getattr(args, "expect_title", None),
        expect_process=getattr(args, "expect_process", None),
    )


def has_expected_guard(args: argparse.Namespace) -> bool:
    return bool(getattr(args, "expect_title", None) or getattr(args, "expect_process", None))


def select_token_from_args(args: argparse.Namespace, clickable: bool = False) -> tuple[dict[str, object] | None, list[dict[str, object]], str | None, Path | None]:
    tokens_path = Path(args.tokens_path).expanduser() if args.tokens_path else None
    token_data = tokens.load_tokens(tokens_path)
    token, candidates, selection_error = tokens.select_token(
        token_data,
        token_id=args.token_id,
        key=args.key,
        text=args.text,
        name=args.name,
        source=args.source,
        token_type=args.token_type,
        clickable=clickable,
        first=args.first,
        case_sensitive=args.case_sensitive,
        match_mode=args.match_mode,
        min_confidence=args.min_confidence,
        sort=args.sort,
    )
    return token, candidates, selection_error, tokens_path


def execute(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    command = args.command
    if command == "observe":
        output = resolve_output_path(args.output, "latest.bmp")
        shot = screen.screenshot(output)
        payload = ok(screenshot=shot, screen=screen.screen_info(), active_window=windows.active_window_json())
        return payload, 0

    if command == "observe-window":
        info = windows.resolve_window(hwnd=args.hwnd, title=args.title, exact=args.exact)
        if info is None:
            return error("No matching window", hwnd=args.hwnd, title=args.title), 2
        output = resolve_output_path(args.output, "window.bmp")
        shot = screen.screenshot_window(output, info.hwnd, backend=args.capture_backend, allow_fallback=not args.no_fallback)
        return ok(window=info.as_dict(), screenshot=shot, mode="background", background=True, focused=False), 0

    if command == "screenshot":
        output = resolve_output_path(args.output, "screenshot.bmp")
        return ok(screenshot=screen.screenshot(output)), 0

    if command == "screen":
        return ok(screen=screen.screen_info(), cursor={"x": input_ctl.cursor_position()[0], "y": input_ctl.cursor_position()[1]}), 0

    if command == "active-window":
        return ok(active_window=windows.active_window_json()), 0

    if command == "windows":
        items = [item.as_dict() for item in windows.visible_windows(args.include_empty_titles)]
        return ok(windows=items, count=len(items)), 0

    if command == "focus":
        action_args = {"title": args.title, "exact": args.exact}
        target = windows.find_window_by_title(args.title, exact=args.exact)
        target_window = None if target is None else target.as_dict()
        guard = safety.check_window(target_window, expect_title=args.title)
        if args.dry_run:
            return traced_dry_run(command, action_args, guard=guard, target_window=target_window, backend="foreground.focus", allow_foreground=args.allow_foreground), 0
        if not args.allow_foreground:
            return foreground_blocked(command, action_args, "foreground.focus", guard=guard, target_window=target_window), 2
        info = windows.focus_window(args.title, exact=args.exact)
        if info is None:
            return error("No matching visible window", **action_args), 2
        target_window = info.as_dict()
        guard = safety.check_window(target_window, expect_title=args.title)
        safety.throttle()
        payload = traced_ok(command, focused=target_window, guard=guard, target_window=target_window, backend="foreground.focus", allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command == "launch":
        command_line = " ".join(args.launch_command).strip()
        if not command_line:
            return error("launch requires a command"), 2
        action_args = {"command": command_line, "wait_title": args.wait_title, "focus": args.focus, "timeout": args.timeout}
        if args.dry_run:
            return traced_dry_run("launch", action_args, backend="foreground.launch", requires_foreground=bool(args.focus), allow_foreground=args.allow_foreground), 0
        if args.focus and not args.allow_foreground:
            return foreground_blocked("launch", action_args, "foreground.focus"), 2
        pid = windows.launch(command_line)
        waited = None
        if args.wait_title:
            waited = windows.wait_for_window(args.wait_title, timeout=args.timeout)
            if waited and args.focus:
                waited = windows.focus_window(args.wait_title) or waited
        payload = traced_ok("launch", command=command_line, pid=pid, waited_window=None if waited is None else waited.as_dict(), backend="foreground.launch", requires_foreground=bool(args.focus), allow_foreground=args.allow_foreground)
        logs.log_action("launch", action_args, payload)
        return payload, 0

    if command == "click":
        action_args = {"x": args.x, "y": args.y, "button": args.button, "clicks": args.clicks}
        backend = background.FOREGROUND_BACKENDS.get(command, "foreground.action")
        if args.dry_run:
            guard = guard_for_args(args)
            return traced_dry_run(command, action_args, guard=guard, target_window=guard.get("checked_window"), backend=backend, allow_foreground=args.allow_foreground), 0
        if not getattr(args, "allow_foreground", False):
            guard = guard_for_args(args)
            return foreground_blocked(command, action_args, backend, guard=guard, target_window=guard.get("checked_window")), 2
        guard = require_guard(args)
        input_ctl.click(args.x, args.y, button=args.button, clicks=args.clicks)
        safety.throttle(args.delay)
        payload = traced_ok(command, cursor={"x": args.x, "y": args.y}, guard=guard, target_window=guard.get("checked_window"), after=maybe_after(args.after), backend=backend, allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command == "move":
        action_args = {"x": args.x, "y": args.y}
        backend = background.FOREGROUND_BACKENDS.get(command, "foreground.action")
        if args.dry_run:
            guard = guard_for_args(args)
            return traced_dry_run(command, action_args, guard=guard, target_window=guard.get("checked_window"), backend=backend, allow_foreground=args.allow_foreground), 0
        if not getattr(args, "allow_foreground", False):
            guard = guard_for_args(args)
            return foreground_blocked(command, action_args, backend, guard=guard, target_window=guard.get("checked_window")), 2
        guard = require_guard(args)
        input_ctl.move(args.x, args.y)
        safety.throttle(args.delay)
        payload = traced_ok(command, cursor={"x": args.x, "y": args.y}, guard=guard, target_window=guard.get("checked_window"), after=maybe_after(args.after), backend=backend, allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command == "type":
        action_args = {"text_length": len(args.text), "interval": args.interval}
        backend = background.FOREGROUND_BACKENDS.get(command, "foreground.action")
        if args.dry_run:
            guard = guard_for_args(args)
            return traced_dry_run(command, action_args, guard=guard, target_window=guard.get("checked_window"), backend=backend, allow_foreground=args.allow_foreground), 0
        if not getattr(args, "allow_foreground", False):
            guard = guard_for_args(args)
            return foreground_blocked(command, action_args, backend, guard=guard, target_window=guard.get("checked_window")), 2
        guard = require_guard(args)
        input_ctl.type_text(args.text, interval=args.interval)
        safety.throttle(args.delay)
        payload = traced_ok(command, typed_chars=len(args.text), guard=guard, target_window=guard.get("checked_window"), after=maybe_after(args.after), backend=backend, allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command == "paste":
        action_args = {"text_length": len(args.text)}
        backend = background.FOREGROUND_BACKENDS.get(command, "foreground.action")
        if args.dry_run:
            guard = guard_for_args(args)
            return traced_dry_run(command, action_args, guard=guard, target_window=guard.get("checked_window"), backend=backend, allow_foreground=args.allow_foreground), 0
        if not getattr(args, "allow_foreground", False):
            guard = guard_for_args(args)
            return foreground_blocked(command, action_args, backend, guard=guard, target_window=guard.get("checked_window")), 2
        guard = require_guard(args)
        clipboard_ctl.paste_text(args.text)
        safety.throttle(args.delay)
        payload = traced_ok(command, pasted_chars=len(args.text), guard=guard, target_window=guard.get("checked_window"), after=maybe_after(args.after), backend=backend, allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command == "hotkey":
        action_args = {"keys": args.keys}
        backend = background.FOREGROUND_BACKENDS.get(command, "foreground.action")
        if args.dry_run:
            guard = guard_for_args(args)
            return traced_dry_run(command, action_args, guard=guard, target_window=guard.get("checked_window"), backend=backend, allow_foreground=args.allow_foreground), 0
        if not getattr(args, "allow_foreground", False):
            guard = guard_for_args(args)
            return foreground_blocked(command, action_args, backend, guard=guard, target_window=guard.get("checked_window")), 2
        guard = require_guard(args)
        input_ctl.hotkey(args.keys)
        safety.throttle(args.delay)
        payload = traced_ok(command, keys=args.keys, guard=guard, target_window=guard.get("checked_window"), after=maybe_after(args.after), backend=backend, allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command == "key":
        action_args = {"key": args.key}
        backend = background.FOREGROUND_BACKENDS.get(command, "foreground.action")
        if args.dry_run:
            guard = guard_for_args(args)
            return traced_dry_run(command, action_args, guard=guard, target_window=guard.get("checked_window"), backend=backend, allow_foreground=args.allow_foreground), 0
        if not getattr(args, "allow_foreground", False):
            guard = guard_for_args(args)
            return foreground_blocked(command, action_args, backend, guard=guard, target_window=guard.get("checked_window")), 2
        guard = require_guard(args)
        input_ctl.press_key(args.key)
        safety.throttle(args.delay)
        payload = traced_ok(command, key=args.key, guard=guard, target_window=guard.get("checked_window"), after=maybe_after(args.after), backend=backend, allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command == "scroll":
        action_args = {"amount": args.amount}
        backend = background.FOREGROUND_BACKENDS.get(command, "foreground.action")
        if args.dry_run:
            guard = guard_for_args(args)
            return traced_dry_run(command, action_args, guard=guard, target_window=guard.get("checked_window"), backend=backend, allow_foreground=args.allow_foreground), 0
        if not getattr(args, "allow_foreground", False):
            guard = guard_for_args(args)
            return foreground_blocked(command, action_args, backend, guard=guard, target_window=guard.get("checked_window")), 2
        guard = require_guard(args)
        input_ctl.scroll(args.amount)
        safety.throttle(args.delay)
        payload = traced_ok(command, amount=args.amount, guard=guard, target_window=guard.get("checked_window"), after=maybe_after(args.after), backend=backend, allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command == "wait":
        time.sleep(max(0, args.seconds))
        return ok(waited_seconds=args.seconds), 0

    if command == "tokenize":
        output_path = Path(args.output).expanduser() if args.output else None
        data = tokens.tokenize(
            output_path=output_path,
            include_uia=not args.no_uia,
            include_ocr=not args.no_ocr,
            compact=args.compact,
            active_window_only=args.active_window_only,
            dedupe=args.dedupe,
            background_mode=args.background,
            title=args.title,
            hwnd=args.hwnd,
            exact=args.exact,
            capture_backend=args.capture_backend,
            allow_capture_fallback=not args.no_capture_fallback,
        )
        return ok(tokenize=data, tokens_path=str(output_path or tokens.default_tokens_path())), 0

    if command == "tokens":
        tokens_path = Path(args.tokens_path).expanduser() if args.tokens_path else None
        token_data = tokens.load_tokens(tokens_path)
        matches = tokens.filter_tokens(
            token_data,
            clickable=args.clickable,
            source=args.source,
            token_type=args.token_type,
            text=args.text,
            name=args.name,
            case_sensitive=args.case_sensitive,
            match_mode=args.match_mode,
            min_confidence=args.min_confidence,
            limit=args.limit,
            sort=args.sort,
        )
        output_tokens = tokens.compact_tokens(matches) if args.compact else matches
        return ok(tokens=output_tokens, count=len(output_tokens), tokens_path=str(tokens_path or tokens.default_tokens_path()), compact=args.compact), 0

    if command == "resolve-token":
        tokens_path = Path(args.tokens_path).expanduser() if args.tokens_path else None
        token_data = tokens.load_tokens(tokens_path)
        token, candidates, selection_error = tokens.select_token(
            token_data,
            token_id=args.token_id,
            key=args.key,
            text=args.text,
            name=args.name,
            source=args.source,
            token_type=args.token_type,
            clickable=args.clickable,
            first=args.first,
            case_sensitive=args.case_sensitive,
            match_mode=args.match_mode,
            min_confidence=args.min_confidence,
            sort=args.sort,
        )
        output_token = tokens.compact_tokens([token])[0] if args.compact and token else token
        output_candidates = tokens.compact_tokens(candidates) if args.compact else candidates
        return ok(
            resolved=token is not None and selection_error is None,
            token=output_token,
            candidates=output_candidates,
            count=len(candidates),
            selection_error=selection_error,
            tokens_path=str(tokens_path or tokens.default_tokens_path()),
            match_mode=args.match_mode,
        ), 0

    if command == "click-token":
        tokens_path = Path(args.tokens_path).expanduser() if args.tokens_path else None
        token_data = tokens.load_tokens(tokens_path)
        token, candidates, selection_error = tokens.select_token(
            token_data,
            token_id=args.token_id,
            key=args.key,
            text=args.text,
            name=args.name,
            source=args.source,
            token_type=args.token_type,
            clickable=True,
            first=args.first,
            case_sensitive=args.case_sensitive,
            match_mode=args.match_mode,
            min_confidence=args.min_confidence,
            sort=args.sort,
        )
        if selection_error == "ambiguous":
            return error("Token query matched multiple candidates; pass --first or narrow the query", candidates=candidates, count=len(candidates)), 2
        if token is None:
            return error("Token not found", token_id=args.token_id, key=args.key, text=args.text, name=args.name, source=args.source, type=args.token_type, tokens_path=str(tokens_path or tokens.default_tokens_path())), 2
        try:
            center = tokens.validate_clickable_token(token)
        except ValueError as exc:
            return error(str(exc), token=token), 2
        action_args = {
            "token_id": token.get("id"),
            "key": token.get("key") or args.key,
            "text": args.text,
            "name": args.name,
            "source": args.source,
            "type": args.token_type,
            "match_mode": args.match_mode,
            "min_confidence": args.min_confidence,
            "first": args.first,
            "x": center["x"],
            "y": center["y"],
            "button": args.button,
            "tokens_path": str(tokens_path or tokens.default_tokens_path()),
        }
        backend = background.FOREGROUND_BACKENDS.get(command, "foreground.action")
        if args.dry_run:
            guard = guard_for_args(args)
            return traced_dry_run(command, action_args, token=token, guard=guard, target_window=guard.get("checked_window"), backend=backend, allow_foreground=args.allow_foreground), 0
        if not getattr(args, "allow_foreground", False):
            guard = guard_for_args(args)
            return foreground_blocked(command, action_args, backend, token=token, guard=guard, target_window=guard.get("checked_window"), after=None), 2
        guard = require_guard(args)
        input_ctl.click(center["x"], center["y"], button=args.button)
        safety.throttle(args.delay)
        payload = traced_ok(command, token=token, guard=guard, target_window=guard.get("checked_window"), after=maybe_after(args.after), backend=backend, allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command in {"invoke-token", "set-token-text", "select-token", "scroll-token"}:
        action = {"invoke-token": "invoke", "set-token-text": "set_value", "select-token": "select", "scroll-token": "scroll"}[command]
        token, candidates, selection_error, tokens_path = select_token_from_args(args)
        if selection_error == "ambiguous":
            return error("Token query matched multiple candidates; pass --first or narrow the query", candidates=candidates, count=len(candidates), mode="background"), 2
        if token is None:
            return error("Token not found", token_id=args.token_id, key=args.key, text=args.text, name=args.name, source=args.source, type=args.token_type, tokens_path=str(tokens_path or tokens.default_tokens_path()), mode="background"), 2
        target_window = target_window_for_token(token)
        guard = guard_for_window(args, target_window)
        if has_expected_guard(args) and not guard.get("passed"):
            result = {
                "ok": False,
                "error": guard.get("error") or "Target window guard failed",
                "action": action,
                "mode": "background",
                "backend": background.BACKGROUND_ACTION_BACKENDS.get(action, f"uia.{action}"),
                "background_supported": bool(token.get("background_supported")),
                "requires_foreground": bool(token.get("requires_foreground")),
                "dry_run": args.dry_run,
                "token": token,
            }
            payload = traced_result(command, {**result, "guard": guard, "target_window": target_window, "tokens_path": str(tokens_path or tokens.default_tokens_path()), "background_only": args.background_only, "allow_foreground": args.allow_foreground})
            return payload, 2
        result = background.background_action_payload(
            action,
            token,
            dry_run=args.dry_run,
            value=getattr(args, "value", None),
            amount=getattr(args, "amount", None),
        )
        after = background.capture_after_window(target_window, bool(args.after and not args.dry_run and result.get("ok")), backend=args.after_backend, allow_fallback=not args.no_after_fallback)
        payload = traced_result(command, {**result, "guard": guard, "target_window": target_window, "tokens_path": str(tokens_path or tokens.default_tokens_path()), "background_only": args.background_only, "allow_foreground": args.allow_foreground, "after": after})
        if not args.dry_run and payload.get("ok"):
            logs.log_action(command, {"token_id": token.get("id"), "key": token.get("key"), "action": action, "tokens_path": str(tokens_path or tokens.default_tokens_path()), "after": bool(args.after)}, payload)
        return payload, 0 if payload.get("ok") else 2

    if command == "compat-window":
        report = compat.window_report(
            hwnd=args.hwnd,
            title=args.title,
            exact=args.exact,
            capture_backend=args.capture_backend,
            allow_fallback=not args.no_fallback,
            include_screenshot=not args.no_screenshot,
            max_depth=max(0, args.max_depth),
        )
        if not report.get("ok"):
            return error(str(report.get("error") or "compat-window failed"), compat=report), 2
        return ok(compat=report), 0

    if command == "wait-window":
        info = windows.wait_for_window(args.title, timeout=args.timeout, exact=args.exact, poll_interval=args.poll_interval)
        if info is None:
            return ok(query=args.title, match=None, timeout=args.timeout), 0
        return ok(query=args.title, match=info.as_dict(), timeout=args.timeout), 0

    if command == "wait-text":
        data = tokens.wait_for_text(args.text, timeout=args.timeout, poll_interval=args.poll_interval, case_sensitive=args.case_sensitive)
        return ok(**data, timeout=args.timeout), 0

    if command == "wait-token":
        data = tokens.wait_for_token(args.text, timeout=args.timeout, poll_interval=args.poll_interval, case_sensitive=args.case_sensitive)
        return ok(**data, timeout=args.timeout), 0

    if command == "trace":
        path = Path(args.path).expanduser() if getattr(args, "path", None) else None
        if args.trace_command == "list":
            return ok(trace=trace.list_trace(path)), 0
        if args.trace_command == "show":
            return ok(trace=trace.show_trace(limit=args.limit, path=path)), 0
        if args.trace_command == "export":
            output = Path(args.output).expanduser() if args.output else None
            return ok(trace=trace.export_trace(output=output, path=path)), 0
        if args.trace_command == "doctor":
            return ok(trace=trace.doctor_trace(path)), 0
        return error(f"Unknown trace command: {args.trace_command}"), 2

    if command == "ocr":
        path = Path(args.image).expanduser() if args.image else None
        return ok(ocr=ocr.recognize(path)), 0

    if command == "find-text":
        path = Path(args.image).expanduser() if args.image else None
        data = ocr.find_text(args.text, path, case_sensitive=args.case_sensitive)
        return ok(**data, count=len(data["matches"])), 0

    if command == "click-text":
        path = Path(args.image).expanduser() if args.image else None
        data = ocr.find_text(args.text, path, case_sensitive=args.case_sensitive)
        matches = data["matches"]
        if not matches:
            return error("No matching text found", query=args.text, image_path=data["image_path"]), 2
        first = matches[0]
        center = first["center"]
        action_args = {"text": args.text, "x": center["x"], "y": center["y"]}
        backend = background.FOREGROUND_BACKENDS.get(command, "foreground.action")
        if args.dry_run:
            guard = guard_for_args(args)
            return traced_dry_run(command, action_args, match=first, guard=guard, target_window=guard.get("checked_window"), backend=backend, allow_foreground=args.allow_foreground), 0
        if not getattr(args, "allow_foreground", False):
            guard = guard_for_args(args)
            return foreground_blocked(command, action_args, backend, match=first, guard=guard, target_window=guard.get("checked_window")), 2
        guard = require_guard(args)
        input_ctl.click(center["x"], center["y"])
        safety.throttle(args.delay)
        payload = traced_ok(command, match=first, guard=guard, target_window=guard.get("checked_window"), after=maybe_after(args.after), backend=backend, allow_foreground=args.allow_foreground)
        logs.log_action(command, action_args, payload)
        return payload, 0

    if command == "inspect-window":
        return ok(inspect=inspect_window(hwnd=args.hwnd, title=args.title, exact=args.exact, max_depth=max(0, args.max_depth)), mode="background", background=True), 0

    if command == "inspect":
        return ok(inspect=inspect_active_window(max_depth=max(0, args.max_depth))), 0

    return error(f"Unknown command: {command}"), 2


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        payload, exit_code = execute(args)
    except Exception as exc:
        payload, exit_code = error(str(exc), exception=type(exc).__name__), 1
    return print_json(payload, exit_code)


if __name__ == "__main__":
    sys.exit(main())

