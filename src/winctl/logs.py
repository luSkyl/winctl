from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

from .jsonutil import now_iso, to_jsonable
from .paths import runs_dir
from .windows import active_window_json


def action_log_path() -> Path:
    return runs_dir() / "actions.jsonl"


def current_session_id() -> str:
    return os.environ.get("WINCTL_SESSION_ID") or "default"


def trace_context(command: str, request_id: str | None = None) -> dict[str, str | None]:
    return {
        "trace_id": f"tr_{uuid.uuid4().hex[:12]}",
        "session_id": current_session_id(),
        "request_id": request_id,
        "tool": "winctl",
        "source": command,
    }


def log_action(command: str, args: dict[str, Any], result: dict[str, Any] | None = None) -> None:
    context = {key: result.get(key) for key in ("trace_id", "session_id", "request_id", "tool", "source") if isinstance(result, dict) and key in result}
    if "trace_id" not in context:
        context.update(trace_context(command))
    entry = {
        "timestamp": now_iso(),
        "monotonic_ms": int(time.monotonic() * 1000),
        "command": command,
        **context,
        "args": args,
        "active_window": active_window_json(),
        "result": result,
    }
    path = action_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(to_jsonable(entry), ensure_ascii=False) + "\n")
