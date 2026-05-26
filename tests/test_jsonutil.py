from __future__ import annotations

import json

from winctl.jsonutil import print_json, to_jsonable


def test_to_jsonable_escapes_lone_surrogates_for_utf8_output() -> None:
    payload = to_jsonable({"text": "bad\ud800"})
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    assert b"\\\\ud800" in encoded


def test_print_json_writes_utf8_bytes(capsysbinary) -> None:
    exit_code = print_json({"ok": True, "text": "ힰ"}, 7)
    captured = capsysbinary.readouterr()
    assert exit_code == 7
    assert "ힰ".encode("utf-8") in captured.out
