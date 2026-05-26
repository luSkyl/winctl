from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .logs import action_log_path
from .paths import runs_dir
from .jsonutil import to_jsonable


def read_entries(path: Path | None = None) -> list[dict[str, Any]]:
    target = path or action_log_path()
    if not target.exists():
        return []
    entries: list[dict[str, Any]] = []
    with target.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                entries.append({"line": line_number, "invalid": True, "error": str(exc), "raw": line})
                continue
            if isinstance(value, dict):
                value.setdefault("line", line_number)
                entries.append(value)
    return entries


def list_trace(path: Path | None = None) -> dict[str, Any]:
    entries = read_entries(path)
    commands: dict[str, int] = {}
    for entry in entries:
        command = str(entry.get("command") or "unknown")
        commands[command] = commands.get(command, 0) + 1
    return {
        "path": str(path or action_log_path()),
        "count": len(entries),
        "commands": commands,
        "first_timestamp": entries[0].get("timestamp") if entries else None,
        "last_timestamp": entries[-1].get("timestamp") if entries else None,
    }


def show_trace(limit: int = 20, path: Path | None = None) -> dict[str, Any]:
    entries = read_entries(path)
    safe_limit = max(0, limit)
    selected = entries[-safe_limit:] if safe_limit else []
    return {"path": str(path or action_log_path()), "count": len(entries), "limit": safe_limit, "entries": selected}


def export_trace(output: Path | None = None, path: Path | None = None) -> dict[str, Any]:
    entries = read_entries(path)
    target = output or runs_dir() / "trace.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {"source": str(path or action_log_path()), "count": len(entries), "entries": entries}
    with target.open("w", encoding="utf-8") as file:
        json.dump(to_jsonable(payload), file, ensure_ascii=False, indent=2)
    return {"output": str(target), "count": len(entries)}



ACTION_COMMANDS = {"click", "move", "type", "paste", "hotkey", "key", "scroll", "click-token", "click-text"}


def doctor_trace(path: Path | None = None) -> dict[str, Any]:
    entries = read_entries(path)
    issues: list[dict[str, Any]] = []
    summary = {
        "entries": len(entries),
        "invalid_entries": 0,
        "failed_results": 0,
        "missing_guard": 0,
        "failed_guard": 0,
        "missing_after": 0,
        "missing_trace_id": 0,
    }
    for index, entry in enumerate(entries, start=1):
        command = str(entry.get("command") or "unknown")
        result = entry.get("result") if isinstance(entry.get("result"), dict) else {}
        line = entry.get("line", index)
        if entry.get("invalid"):
            summary["invalid_entries"] += 1
            issues.append({"line": line, "command": command, "kind": "invalid_entry", "message": entry.get("error")})
            continue
        if not entry.get("trace_id"):
            summary["missing_trace_id"] += 1
            issues.append({"line": line, "command": command, "kind": "missing_trace_id", "message": "Trace entry has no trace_id"})
        if isinstance(result, dict) and result.get("ok") is False:
            summary["failed_results"] += 1
            issues.append({"line": line, "command": command, "kind": "failed_result", "message": result.get("error")})
        if command in ACTION_COMMANDS:
            guard = result.get("guard") if isinstance(result, dict) else None
            if not isinstance(guard, dict):
                summary["missing_guard"] += 1
                issues.append({"line": line, "command": command, "kind": "missing_guard", "message": "Action result has no guard audit"})
            elif guard.get("passed") is not True:
                summary["failed_guard"] += 1
                issues.append({"line": line, "command": command, "kind": "failed_guard", "message": guard.get("error")})
            if isinstance(result, dict) and not result.get("after"):
                summary["missing_after"] += 1
                issues.append({"line": line, "command": command, "kind": "missing_after", "message": "Action did not include after verification screenshot"})
    return {
        "path": str(path or action_log_path()),
        "ok": not issues,
        "summary": summary,
        "issues": issues,
        "recommendations": _doctor_recommendations(summary),
    }


def _doctor_recommendations(summary: dict[str, int]) -> list[str]:
    recommendations: list[str] = []
    if summary.get("missing_trace_id"):
        recommendations.append("Upgrade action logging or re-run with WinCtl v0.5+ to include trace_id.")
    if summary.get("missing_guard") or summary.get("failed_guard"):
        recommendations.append("Use --expect-title or --expect-process for action commands when targeting a specific window.")
    if summary.get("missing_after"):
        recommendations.append("Use --after on high-value actions to capture post-action evidence.")
    if summary.get("failed_results"):
        recommendations.append("Inspect failed action entries before replaying or continuing automation.")
    return recommendations
