from __future__ import annotations

from winctl.cli import build_parser, execute
from winctl import tokens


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


def test_click_token_dry_run_reads_tokens_file(tmp_path) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {
                    "id": 7,
                    "type": "button",
                    "text": "OK",
                    "name": "OK",
                    "source": "uia",
                    "rect": {"left": 10, "top": 20, "right": 50, "bottom": 60, "width": 40, "height": 40},
                    "center": {"x": 30, "y": 40},
                    "confidence": 1.0,
                    "clickable": True,
                    "metadata": {},
                }
            ]
        },
        tokens_path,
    )
    parser = build_parser()
    args = parser.parse_args(["click-token", "7", "--tokens-path", str(tokens_path), "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["dry_run"] is True
    assert payload["args"]["x"] == 30
    assert payload["args"]["y"] == 40


def test_click_token_missing_returns_error(tmp_path) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens({"tokens": []}, tokens_path)
    parser = build_parser()
    args = parser.parse_args(["click-token", "99", "--tokens-path", str(tokens_path), "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 2
    assert payload["ok"] is False
    assert payload["error"] == "Token not found"


def test_token_sorting_prefers_sources_then_position() -> None:
    raw_tokens = [
        {"source": "ocr", "text": "B", "rect": {"top": 1, "left": 1}, "name": None},
        {"source": "uia", "text": "C", "rect": {"top": 100, "left": 100}, "name": None},
        {"source": "active_window", "text": "A", "rect": {"top": 999, "left": 999}, "name": None},
        {"source": "uia", "text": "D", "rect": {"top": 10, "left": 5}, "name": None},
    ]
    sorted_tokens = tokens._sort_tokens(raw_tokens)
    assert [token["text"] for token in sorted_tokens] == ["A", "D", "C", "B"]


def test_wait_commands_parse() -> None:
    parser = build_parser()
    assert parser.parse_args(["wait-window", "Notepad", "--timeout", "1"]).command == "wait-window"
    assert parser.parse_args(["wait-text", "Done", "--timeout", "1"]).command == "wait-text"
    assert parser.parse_args(["wait-token", "OK", "--timeout", "1"]).command == "wait-token"


def test_tokens_filter_and_compact(tmp_path) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {"id": 1, "source": "uia", "type": "button", "text": "OK", "name": "OK", "center": {"x": 1, "y": 2}, "clickable": True},
                {"id": 2, "source": "ocr", "type": "text", "text": "Cancel", "name": "Cancel", "center": {"x": 3, "y": 4}, "clickable": True},
            ]
        },
        tokens_path,
    )
    parser = build_parser()
    args = parser.parse_args(["tokens", "--tokens-path", str(tokens_path), "--source", "uia", "--clickable", "--compact"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["count"] == 1
    assert payload["tokens"][0] == {"id": 1, "key": None, "source": "uia", "type": "button", "text": "OK", "name": "OK", "center": {"x": 1, "y": 2}, "clickable": True, "score": None, "background_supported": None, "requires_foreground": None, "actions": None, "backend": None}


def test_click_token_query_matches_one(tmp_path) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {"id": 1, "source": "uia", "type": "button", "text": "OK", "name": "OK", "center": {"x": 10, "y": 20}, "clickable": True},
            ]
        },
        tokens_path,
    )
    parser = build_parser()
    args = parser.parse_args(["click-token", "--tokens-path", str(tokens_path), "--text", "OK", "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["args"]["token_id"] == 1
    assert payload["guard"]["passed"] is True
    assert payload["trace_id"].startswith("tr_")


def test_click_token_query_ambiguous_requires_first(tmp_path) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {"id": 1, "source": "uia", "type": "button", "text": "OK", "name": "OK", "center": {"x": 10, "y": 20}, "clickable": True},
                {"id": 2, "source": "ocr", "type": "text", "text": "OK", "name": "OK", "center": {"x": 30, "y": 40}, "clickable": True},
            ]
        },
        tokens_path,
    )
    parser = build_parser()
    args = parser.parse_args(["click-token", "--tokens-path", str(tokens_path), "--text", "OK", "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 2
    assert "multiple candidates" in payload["error"]


def test_click_token_query_first_selects_first(tmp_path) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {"id": 1, "source": "uia", "type": "button", "text": "OK", "name": "OK", "center": {"x": 10, "y": 20}, "clickable": True},
                {"id": 2, "source": "ocr", "type": "text", "text": "OK", "name": "OK", "center": {"x": 30, "y": 40}, "clickable": True},
            ]
        },
        tokens_path,
    )
    parser = build_parser()
    args = parser.parse_args(["click-token", "--tokens-path", str(tokens_path), "--text", "OK", "--first", "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["args"]["token_id"] == 1


def test_tokenize_active_window_only_and_compact_parse() -> None:
    parser = build_parser()
    args = parser.parse_args(["tokenize", "--active-window-only", "--compact", "--no-uia", "--no-ocr"])
    assert args.active_window_only is True
    assert args.compact is True



def test_filter_tokens_match_modes_and_min_confidence() -> None:
    token_data = {
        "tokens": [
            {"id": 1, "source": "uia", "type": "button", "text": "OK", "confidence": 1.0, "score": 0.9, "clickable": True},
            {"id": 2, "source": "ocr", "type": "text", "text": "OK Cancel", "confidence": 0.4, "score": 0.2, "clickable": True},
        ]
    }
    exact = tokens.filter_tokens(token_data, text="OK", match_mode="exact", min_confidence=0.5)
    regex = tokens.filter_tokens(token_data, text="^OK", match_mode="regex")
    assert [token["id"] for token in exact] == [1]
    assert [token["id"] for token in regex] == [1, 2]


def test_normalize_token_adds_key_score_and_dedupe() -> None:
    raw = {
        "source": "uia",
        "type": "button",
        "text": "OK",
        "name": "OK",
        "rect": {"left": 0, "top": 0, "right": 20, "bottom": 20, "width": 20, "height": 20},
        "confidence": 1.0,
        "clickable": True,
        "metadata": {"automation_id": "ok"},
    }
    first = tokens._normalize_token(raw)
    second = tokens._normalize_token(dict(raw))
    assert first is not None and second is not None
    assert first["key"] == second["key"]
    assert first["score"] > 0
    assert len(tokens._dedupe_tokens([first, second])) == 1


def test_resolve_token_returns_candidates_without_action(tmp_path) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {"id": 1, "source": "uia", "type": "button", "text": "OK", "name": "OK", "center": {"x": 10, "y": 20}, "clickable": True},
                {"id": 2, "source": "ocr", "type": "text", "text": "OK", "name": "OK", "center": {"x": 30, "y": 40}, "clickable": True},
            ]
        },
        tokens_path,
    )
    parser = build_parser()
    args = parser.parse_args(["resolve-token", "--tokens-path", str(tokens_path), "--text", "OK", "--compact"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["resolved"] is False
    assert payload["selection_error"] == "ambiguous"
    assert payload["count"] == 2

    args = parser.parse_args(["resolve-token", "--tokens-path", str(tokens_path), "--text", "OK", "--first"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["resolved"] is True
    assert payload["token"]["id"] == 1



def test_background_token_capability_schema() -> None:
    raw = {
        "source": "uia",
        "type": "button",
        "text": "OK",
        "name": "OK",
        "rect": {"left": 0, "top": 0, "right": 20, "bottom": 20, "width": 20, "height": 20},
        "confidence": 1.0,
        "clickable": True,
        "patterns": ["InvokePattern"],
        "metadata": {"automation_id": "ok", "patterns": ["InvokePattern"], "window_hwnd": 123},
    }
    token = tokens._normalize_token(raw)
    assert token is not None
    assert token["background_supported"] is True
    assert token["requires_foreground"] is False
    assert "invoke" in token["actions"]
    assert token["backend"] == "uia"


def test_tokenize_background_options_parse() -> None:
    parser = build_parser()
    args = parser.parse_args(["tokenize", "--background", "--compact", "--title", "Notepad", "--exact"])
    assert args.background is True
    assert args.title == "Notepad"
    assert args.exact is True


def test_invoke_token_dry_run_returns_background_payload(tmp_path) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {
                    "id": 1,
                    "key": "uia:ok",
                    "source": "uia",
                    "type": "button",
                    "text": "OK",
                    "name": "OK",
                    "center": {"x": 10, "y": 20},
                    "clickable": True,
                    "patterns": ["InvokePattern"],
                    "actions": ["invoke", "click"],
                    "background_supported": True,
                    "requires_foreground": False,
                    "backend": "uia",
                    "metadata": {"window_hwnd": 123},
                }
            ]
        },
        tokens_path,
    )
    parser = build_parser()
    args = parser.parse_args(["invoke-token", "--tokens-path", str(tokens_path), "--text", "OK", "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["mode"] == "background"
    assert payload["backend"] == "uia.invoke"
    assert payload["trace_id"].startswith("tr_")
    assert payload["guard"]["passed"] is True


def test_invoke_token_requires_foreground_when_pattern_missing(tmp_path) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {"id": 1, "source": "ocr", "type": "text", "text": "OK", "name": "OK", "center": {"x": 10, "y": 20}, "clickable": True, "patterns": [], "metadata": {}}
            ]
        },
        tokens_path,
    )
    parser = build_parser()
    args = parser.parse_args(["invoke-token", "--tokens-path", str(tokens_path), "--text", "OK", "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 2
    assert payload["requires_foreground"] is True
    assert payload["background_supported"] is False


def test_foreground_click_blocked_by_default() -> None:
    parser = build_parser()
    args = parser.parse_args(["click", "10", "20"])
    payload, exit_code = execute(args)
    assert exit_code == 2
    assert payload["ok"] is False
    assert payload["requires_foreground"] is True
    assert payload["allow_foreground"] is False


def test_invoke_token_expect_title_checks_target_window(tmp_path, monkeypatch) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {
                    "id": 1,
                    "source": "uia",
                    "type": "button",
                    "text": "OK",
                    "name": "OK",
                    "patterns": ["InvokePattern"],
                    "background_supported": True,
                    "requires_foreground": False,
                    "metadata": {"window_hwnd": 123},
                }
            ]
        },
        tokens_path,
    )
    monkeypatch.setattr(
        "winctl.cli.target_window_for_token",
        lambda _token: {"title": "Calculator", "process_name": "calc.exe"},
    )
    parser = build_parser()
    args = parser.parse_args(["invoke-token", "--tokens-path", str(tokens_path), "--text", "OK", "--expect-title", "Notepad", "--dry-run"])
    payload, exit_code = execute(args)
    assert exit_code == 2
    assert payload["ok"] is False
    assert payload["guard"]["passed"] is False
    assert payload["guard"]["checked_window"]["title"] == "Calculator"
    assert payload["mode"] == "background"


def test_v07_capture_backend_and_compat_parse() -> None:
    parser = build_parser()
    observe = parser.parse_args(["observe-window", "--title", "Notepad", "--capture-backend", "bitblt", "--no-fallback"])
    assert observe.capture_backend == "bitblt"
    assert observe.no_fallback is True
    tokenize_args = parser.parse_args(["tokenize", "--background", "--capture-backend", "printwindow", "--no-capture-fallback"])
    assert tokenize_args.capture_backend == "printwindow"
    assert tokenize_args.no_capture_fallback is True
    compat_args = parser.parse_args(["compat-window", "--title", "Notepad", "--no-screenshot"])
    assert compat_args.command == "compat-window"
    assert compat_args.no_screenshot is True


def test_compat_window_command_returns_report(monkeypatch) -> None:
    parser = build_parser()
    monkeypatch.setattr("winctl.cli.compat.window_report", lambda **_kwargs: {"ok": True, "window": {"title": "App"}, "background": {}})
    args = parser.parse_args(["compat-window", "--title", "App", "--no-screenshot"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["compat"]["window"]["title"] == "App"


def test_background_action_after_capture_on_success(tmp_path, monkeypatch) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens.save_tokens(
        {
            "tokens": [
                {
                    "id": 1,
                    "source": "uia",
                    "type": "button",
                    "text": "OK",
                    "name": "OK",
                    "patterns": ["InvokePattern"],
                    "background_supported": True,
                    "requires_foreground": False,
                    "metadata": {"window_hwnd": 123},
                }
            ]
        },
        tokens_path,
    )
    monkeypatch.setattr("winctl.cli.target_window_for_token", lambda _token: {"hwnd": 123, "title": "App", "process_name": "app.exe"})
    monkeypatch.setattr("winctl.cli.background.background_action_payload", lambda *_args, **_kwargs: {"ok": True, "action": "invoke", "mode": "background", "backend": "uia.invoke", "dry_run": False})
    monkeypatch.setattr("winctl.cli.background.capture_after_window", lambda *_args, **_kwargs: {"path": "after.bmp", "backend": "printwindow"})
    monkeypatch.setattr("winctl.cli.logs.log_action", lambda *_args, **_kwargs: None)
    parser = build_parser()
    args = parser.parse_args(["invoke-token", "--tokens-path", str(tokens_path), "--text", "OK", "--after"])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["after"]["backend"] == "printwindow"
    assert payload["target_window"]["hwnd"] == 123
