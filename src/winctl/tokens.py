from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import ocr, screen, windows
from .inspect import inspect_active_window
from .jsonutil import now_iso, to_jsonable
from .paths import runs_dir

SOURCE_ORDER = {"active_window": 0, "uia": 1, "ocr": 2}
CLICKABLE_TYPES = {
    "button",
    "checkbox",
    "combobox",
    "edit",
    "hyperlink",
    "listbox",
    "listitem",
    "menuitem",
    "radioButton",
    "radiobutton",
    "splitbutton",
    "tabitem",
    "treeitem",
}


@dataclass(frozen=True)
class Token:
    id: int
    type: str
    text: str | None
    name: str | None
    source: str
    rect: dict[str, int] | None
    center: dict[str, int] | None
    confidence: float | None
    clickable: bool
    metadata: dict[str, object]

    def as_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "type": self.type,
            "text": self.text,
            "name": self.name,
            "source": self.source,
            "rect": self.rect,
            "center": self.center,
            "confidence": self.confidence,
            "clickable": self.clickable,
            "metadata": self.metadata,
        }


def default_tokens_path() -> Path:
    return runs_dir() / "tokens.json"


def load_tokens(path: Path | None = None) -> dict[str, object]:
    target = path or default_tokens_path()
    if not target.exists():
        raise FileNotFoundError(f"Token file not found: {target}. Run `python -m winctl tokenize` first.")
    with target.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_tokens(payload: dict[str, object], path: Path | None = None) -> Path:
    target = path or default_tokens_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as file:
        json.dump(to_jsonable(payload), file, ensure_ascii=False, indent=2)
    return target


def tokenize(output_path: Path | None = None, include_uia: bool = True, include_ocr: bool = True) -> dict[str, object]:
    started = time.monotonic()
    screenshot_path = runs_dir() / "tokenize.bmp"
    shot = screen.screenshot(screenshot_path)
    active_window = windows.active_window_json()
    diagnostics: list[dict[str, object]] = []

    raw_tokens: list[dict[str, object]] = []
    if active_window:
        raw_tokens.append(_active_window_token(active_window))

    if include_uia:
        uia_tokens, uia_diagnostic = _uia_tokens()
        raw_tokens.extend(uia_tokens)
        if uia_diagnostic:
            diagnostics.append(uia_diagnostic)

    if include_ocr:
        ocr_tokens, ocr_diagnostic = _ocr_tokens(screenshot_path)
        raw_tokens.extend(ocr_tokens)
        if ocr_diagnostic:
            diagnostics.append(ocr_diagnostic)

    sorted_tokens = _sort_tokens(raw_tokens)
    tokens = [Token(id=index + 1, **token).as_dict() for index, token in enumerate(sorted_tokens)]
    payload: dict[str, object] = {
        "generated_at": now_iso(),
        "elapsed_ms": int((time.monotonic() - started) * 1000),
        "screen": screen.screen_info(),
        "active_window": active_window,
        "screenshot": shot,
        "tokens": tokens,
        "count": len(tokens),
        "diagnostics": diagnostics,
    }
    save_tokens(payload, output_path)
    return payload


def find_token_by_id(token_id: int, token_data: dict[str, object]) -> dict[str, object] | None:
    for token in token_data.get("tokens", []):
        if isinstance(token, dict) and token.get("id") == token_id:
            return token
    return None


def find_tokens_by_text(token_data: dict[str, object], text: str, case_sensitive: bool = False) -> list[dict[str, object]]:
    needle = text if case_sensitive else text.casefold()
    matches: list[dict[str, object]] = []
    for token in token_data.get("tokens", []):
        if not isinstance(token, dict):
            continue
        haystacks = [str(value) for value in (token.get("text"), token.get("name")) if value]
        for haystack in haystacks:
            compare = haystack if case_sensitive else haystack.casefold()
            if needle in compare:
                matches.append(token)
                break
    return matches


def validate_clickable_token(token: dict[str, object]) -> dict[str, int]:
    if not token.get("clickable"):
        raise ValueError(f"Token {token.get('id')} is not clickable")
    center = token.get("center")
    if not isinstance(center, dict) or "x" not in center or "y" not in center:
        raise ValueError(f"Token {token.get('id')} does not have a valid center")
    return {"x": int(center["x"]), "y": int(center["y"])}


def wait_for_token(text: str, timeout: float = 10.0, poll_interval: float = 0.5, case_sensitive: bool = False) -> dict[str, object]:
    deadline = time.monotonic() + max(0.0, timeout)
    last_payload: dict[str, object] | None = None
    while True:
        payload = tokenize()
        last_payload = payload
        matches = find_tokens_by_text(payload, text, case_sensitive=case_sensitive)
        if matches:
            return {"query": text, "match": matches[0], "matches": matches, "tokenize": payload}
        if time.monotonic() >= deadline:
            return {"query": text, "match": None, "matches": [], "tokenize": last_payload}
        time.sleep(max(0.05, poll_interval))


def wait_for_text(text: str, timeout: float = 10.0, poll_interval: float = 0.5, case_sensitive: bool = False) -> dict[str, object]:
    deadline = time.monotonic() + max(0.0, timeout)
    last_error: str | None = None
    while True:
        try:
            data = ocr.find_text(text, case_sensitive=case_sensitive)
        except Exception as exc:
            last_error = str(exc)
            return {"query": text, "match": None, "matches": [], "error": last_error}
        matches = data.get("matches", [])
        if matches:
            return {"query": text, "match": matches[0], "matches": matches, "ocr": data}
        if time.monotonic() >= deadline:
            return {"query": text, "match": None, "matches": [], "ocr": data}
        time.sleep(max(0.05, poll_interval))


def _active_window_token(active_window: dict[str, object]) -> dict[str, object]:
    rect = _normalize_rect(active_window.get("rect"))
    title = str(active_window.get("title") or "")
    return {
        "type": "window",
        "text": title,
        "name": title,
        "source": "active_window",
        "rect": rect,
        "center": _center(rect),
        "confidence": 1.0,
        "clickable": rect is not None,
        "metadata": {
            "hwnd": active_window.get("hwnd"),
            "process_name": active_window.get("process_name"),
            "class_name": active_window.get("class_name"),
        },
    }


def _uia_tokens() -> tuple[list[dict[str, object]], dict[str, object] | None]:
    data = inspect_active_window(max_depth=5)
    if not data.get("available"):
        return [], {"source": "uia", "available": False, "error": data.get("error"), "details": data.get("details")}
    if data.get("error"):
        return [], {"source": "uia", "available": True, "error": data.get("error")}
    tree = data.get("tree")
    if not isinstance(tree, dict):
        return [], {"source": "uia", "available": True, "error": "No UIA tree returned"}
    tokens: list[dict[str, object]] = []
    _collect_uia_tokens(tree, tokens)
    return tokens, {"source": "uia", "available": True, "count": len(tokens)}


def _collect_uia_tokens(node: dict[str, object], tokens: list[dict[str, object]]) -> None:
    rect = _normalize_rect(node.get("rect"))
    name = _clean_text(node.get("name"))
    control_type = _clean_text(node.get("control_type")) or "control"
    automation_id = _clean_text(node.get("automation_id"))
    class_name = _clean_text(node.get("class_name"))
    text = name or automation_id or class_name
    if rect and (text or _is_clickable_control(control_type)):
        tokens.append(
            {
                "type": control_type,
                "text": text,
                "name": name,
                "source": "uia",
                "rect": rect,
                "center": _center(rect),
                "confidence": 1.0,
                "clickable": _is_clickable_control(control_type),
                "metadata": {"automation_id": automation_id, "class_name": class_name},
            }
        )
    for child in node.get("children", []) or []:
        if isinstance(child, dict):
            _collect_uia_tokens(child, tokens)


def _ocr_tokens(image_path: Path) -> tuple[list[dict[str, object]], dict[str, object] | None]:
    try:
        data = ocr.recognize(image_path)
    except Exception as exc:
        return [], {"source": "ocr", "available": False, "error": str(exc)}
    tokens: list[dict[str, object]] = []
    for item in data.get("items", []):
        if not isinstance(item, dict):
            continue
        rect = _normalize_rect(item.get("rect"))
        text = _clean_text(item.get("text"))
        if not rect or not text:
            continue
        tokens.append(
            {
                "type": "text",
                "text": text,
                "name": text,
                "source": "ocr",
                "rect": rect,
                "center": _center(rect),
                "confidence": item.get("confidence"),
                "clickable": True,
                "metadata": {},
            }
        )
    return tokens, {"source": "ocr", "available": True, "count": len(tokens), "image_path": data.get("image_path")}


def _sort_tokens(tokens: list[dict[str, object]]) -> list[dict[str, object]]:
    return sorted(tokens, key=lambda token: (_source_rank(token), _rect_value(token, "top"), _rect_value(token, "left"), str(token.get("text") or token.get("name") or "")))


def _source_rank(token: dict[str, object]) -> int:
    return SOURCE_ORDER.get(str(token.get("source")), 99)


def _rect_value(token: dict[str, object], key: str) -> int:
    rect = token.get("rect")
    if isinstance(rect, dict):
        try:
            return int(rect.get(key, 0))
        except (TypeError, ValueError):
            return 0
    return 0


def _normalize_rect(rect: object) -> dict[str, int] | None:
    if not isinstance(rect, dict):
        return None
    try:
        left = int(rect.get("left", 0))
        top = int(rect.get("top", 0))
        if "right" in rect and "bottom" in rect:
            right = int(rect["right"])
            bottom = int(rect["bottom"])
            width = int(rect.get("width", right - left))
            height = int(rect.get("height", bottom - top))
        else:
            width = int(rect.get("width", 0))
            height = int(rect.get("height", 0))
            right = left + width
            bottom = top + height
    except (TypeError, ValueError):
        return None
    if width <= 0 or height <= 0:
        return None
    return {"left": left, "top": top, "right": right, "bottom": bottom, "width": width, "height": height}


def _center(rect: dict[str, int] | None) -> dict[str, int] | None:
    if rect is None:
        return None
    return {"x": rect["left"] + rect["width"] // 2, "y": rect["top"] + rect["height"] // 2}


def _clean_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _is_clickable_control(control_type: str | None) -> bool:
    if not control_type:
        return False
    return control_type.replace(" ", "").casefold() in {item.casefold() for item in CLICKABLE_TYPES}
