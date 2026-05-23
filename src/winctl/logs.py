from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from .jsonutil import now_iso, to_jsonable
from .paths import runs_dir
from .windows import active_window_json


def action_log_path() -> Path:
    return runs_dir() / "actions.jsonl"


def log_action(command: str, args: dict[str, Any], result: dict[str, Any] | None = None) -> None:
    entry = {
        "timestamp": now_iso(),
        "monotonic_ms": int(time.monotonic() * 1000),
        "command": command,
        "args": args,
        "active_window": active_window_json(),
        "result": result,
    }
    path = action_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(to_jsonable(entry), ensure_ascii=False) + "\n")
