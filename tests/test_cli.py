from __future__ import annotations

import json

from winctl.cli import build_parser, execute


def test_parser_accepts_core_commands() -> None:
    parser = build_parser()
    assert parser.parse_args(["observe"]).command == "observe"
    assert parser.parse_args(["click", "1", "2"]).command == "click"
    assert parser.parse_args(["hotkey", "ctrl", "l"]).keys == ["ctrl", "l"]


def test_click_dry_run_returns_json_payload() -> None:
    parser = build_parser()
    args = parser.parse_args(["click", "10", "20", "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["dry_run"] is True
    assert payload["command"] == "click"
    assert payload["args"] == {"x": 10, "y": 20, "button": "left", "clicks": 1}


def test_hotkey_dry_run_returns_keys() -> None:
    parser = build_parser()
    args = parser.parse_args(["hotkey", "ctrl", "l", "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["args"] == {"keys": ["ctrl", "l"]}


def test_action_window_guard_options_parse() -> None:
    parser = build_parser()
    args = parser.parse_args(["paste", "hello", "--dry-run", "--expect-title", "Notepad"])
    assert args.expect_title == "Notepad"
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["dry_run"] is True


def test_launch_options_parse_after_command() -> None:
    parser = build_parser()
    args = parser.parse_args(["launch", "notepad", "--wait-title", "Notepad", "--focus", "--timeout", "5", "--dry-run"])
    assert args.launch_command == ["notepad"]
    assert args.wait_title == "Notepad"
    assert args.focus is True
    assert args.timeout == 5
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["args"]["command"] == "notepad"
