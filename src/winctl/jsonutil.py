from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="milliseconds")


def to_jsonable(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, str):
        return value.encode("utf-8", errors="backslashreplace").decode("utf-8")
    if isinstance(value, dict):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    return value


def print_json(payload: dict[str, Any], exit_code: int = 0) -> int:
    text = json.dumps(to_jsonable(payload), ensure_ascii=False, indent=2)
    sys.stdout.buffer.write((text + "\n").encode("utf-8", errors="backslashreplace"))
    sys.stdout.flush()
    return exit_code


def ok(**payload: Any) -> dict[str, Any]:
    return {"ok": True, "timestamp": now_iso(), **payload}


def error(message: str, **payload: Any) -> dict[str, Any]:
    return {"ok": False, "timestamp": now_iso(), "error": message, **payload}
