from __future__ import annotations

import json

from winctl import mcp, trace
from winctl.cli import build_parser, execute


def test_trace_empty_log(tmp_path) -> None:
    path = tmp_path / "missing.jsonl"
    assert trace.list_trace(path)["count"] == 0
    assert trace.show_trace(path=path)["entries"] == []


def test_trace_show_and_export(tmp_path) -> None:
    log_path = tmp_path / "actions.jsonl"
    log_path.write_text(
        json.dumps({"timestamp": "t1", "command": "click", "args": {}}) + "\n"
        + json.dumps({"timestamp": "t2", "command": "paste", "args": {}}) + "\n",
        encoding="utf-8",
    )
    shown = trace.show_trace(limit=1, path=log_path)
    assert shown["count"] == 2
    assert shown["entries"][0]["command"] == "paste"

    output = tmp_path / "trace.json"
    exported = trace.export_trace(output=output, path=log_path)
    assert exported["count"] == 2
    assert output.exists()


def test_trace_cli_commands_parse_and_run(tmp_path) -> None:
    log_path = tmp_path / "actions.jsonl"
    log_path.write_text(json.dumps({"timestamp": "t1", "command": "click"}) + "\n", encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(["trace", "show", "--limit", "5", "--path", str(log_path)])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["trace"]["count"] == 1


def test_mcp_missing_dependency_message(monkeypatch) -> None:
    def raise_unavailable():
        raise mcp.MCPUnavailable(mcp.INSTALL_HINT)

    monkeypatch.setattr(mcp, "create_server", raise_unavailable)
    assert mcp.main() == 2


def test_mcp_wrappers_are_safe_by_default(tmp_path, monkeypatch) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens_path.write_text(
        json.dumps(
            {
                "tokens": [
                    {"id": 1, "type": "window", "text": "Codex", "name": "Codex", "source": "active_window", "center": {"x": 1, "y": 2}, "clickable": True}
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(mcp.tokens, "default_tokens_path", lambda: tokens_path)
    monkeypatch.setattr(mcp.tokens, "load_tokens", lambda: json.loads(tokens_path.read_text(encoding="utf-8")))
    result = mcp.click_token(text="Codex", dry_run=True, source="active_window", type="window")
    assert result["ok"] is True
    assert result["dry_run"] is True
    assert result["trace_id"].startswith("tr_")
    assert result["target_window"] == result["guard"]["checked_window"]



def test_trace_doctor_reports_safety_gaps(tmp_path) -> None:
    log_path = tmp_path / "actions.jsonl"
    log_path.write_text(
        json.dumps({"timestamp": "t1", "command": "click", "result": {"ok": True}}) + "\n"
        + json.dumps({"timestamp": "t2", "command": "paste", "trace_id": "tr_ok", "result": {"ok": False, "error": "boom", "guard": {"passed": False, "error": "bad"}}}) + "\n",
        encoding="utf-8",
    )
    report = trace.doctor_trace(log_path)
    assert report["ok"] is False
    assert report["summary"]["missing_trace_id"] == 1
    assert report["summary"]["missing_guard"] == 1
    assert report["summary"]["failed_results"] == 1


def test_trace_doctor_cli_command(tmp_path) -> None:
    log_path = tmp_path / "actions.jsonl"
    log_path.write_text(json.dumps({"timestamp": "t1", "command": "click", "result": {"ok": True}}) + "\n", encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(["trace", "doctor", "--path", str(log_path)])
    payload, exit_code = execute(args)
    assert exit_code == 0
    assert payload["trace"]["summary"]["missing_trace_id"] == 1


def test_mcp_list_and_resolve_token_support_query_options(tmp_path, monkeypatch) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens_path.write_text(
        json.dumps(
            {
                "tokens": [
                    {"id": 1, "source": "uia", "type": "button", "text": "Submit", "name": "Submit", "center": {"x": 1, "y": 2}, "confidence": 1.0, "clickable": True},
                    {"id": 2, "source": "ocr", "type": "text", "text": "Submit", "name": "Submit", "center": {"x": 3, "y": 4}, "confidence": 0.7, "clickable": True},
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(mcp.tokens, "default_tokens_path", lambda: tokens_path)
    listed = mcp.list_tokens(text="Submit", source="uia", type="button", compact=True)
    resolved = mcp.resolve_token(text="Submit", source="uia", type="button", compact=True)
    assert listed["count"] == 1
    assert resolved["resolved"] is True
    assert resolved["token"]["id"] == 1



def test_trace_doctor_detects_unauthorized_foreground(tmp_path) -> None:
    log_path = tmp_path / "actions.jsonl"
    log_path.write_text(
        json.dumps(
            {
                "timestamp": "t1",
                "command": "click",
                "trace_id": "tr_bad",
                "result": {
                    "ok": True,
                    "mode": "foreground",
                    "allow_foreground": False,
                    "dry_run": False,
                    "guard": {"passed": True},
                    "target_window": {"title": "App"},
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    report = trace.doctor_trace(log_path)
    assert report["summary"]["unauthorized_foreground"] == 1
    assert any(issue["kind"] == "unauthorized_foreground" for issue in report["issues"])


def test_mcp_blocks_foreground_actions_by_default() -> None:
    result = mcp.paste_text("hello", dry_run=False)
    assert result["ok"] is False
    assert result["requires_foreground"] is True
    assert result["allow_foreground"] is False


def test_mcp_invoke_token_dry_run(tmp_path, monkeypatch) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens_path.write_text(
        json.dumps(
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
                        "clickable": True,
                        "metadata": {"window_hwnd": 123},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(mcp.tokens, "default_tokens_path", lambda: tokens_path)
    result = mcp.invoke_token(text="OK", dry_run=True)
    assert result["ok"] is True
    assert result["mode"] == "background"
    assert result["backend"] == "uia.invoke"


def test_mcp_invoke_token_expect_title_checks_target_window(tmp_path, monkeypatch) -> None:
    tokens_path = tmp_path / "tokens.json"
    tokens_path.write_text(
        json.dumps(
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
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(mcp.tokens, "default_tokens_path", lambda: tokens_path)
    monkeypatch.setattr(mcp.background, "target_window_for_token", lambda _token: {"title": "Calculator", "process_name": "calc.exe"})
    result = mcp.invoke_token(text="OK", dry_run=True, expect_title="Notepad")
    assert result["ok"] is False
    assert result["mode"] == "background"
    assert result["guard"]["passed"] is False
    assert result["guard"]["checked_window"]["title"] == "Calculator"


def test_trace_doctor_reports_background_missing_after(tmp_path) -> None:
    log_path = tmp_path / "actions.jsonl"
    log_path.write_text(
        json.dumps(
            {
                "timestamp": "t1",
                "command": "invoke-token",
                "trace_id": "tr_bg",
                "result": {
                    "ok": True,
                    "mode": "background",
                    "dry_run": False,
                    "guard": {"passed": True},
                    "target_window": {"title": "App"},
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    report = trace.doctor_trace(log_path)
    assert report["summary"]["missing_after"] == 1
    assert any(issue["message"] == "Background action did not include after evidence" for issue in report["issues"])


def test_mcp_compat_window_delegates(monkeypatch) -> None:
    monkeypatch.setattr(mcp.compat, "window_report", lambda **_kwargs: {"ok": True, "window": {"title": "App"}})
    result = mcp.compat_window(title="App", include_screenshot=False)
    assert result["ok"] is True
    assert result["window"]["title"] == "App"
