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
    result = mcp.click_token(text="Codex", dry_run=True)
    assert result["ok"] is True
    assert result["dry_run"] is True
