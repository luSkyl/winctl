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

