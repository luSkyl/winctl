# Token Schema

WinCtl tokens represent screen elements that an agent may inspect, resolve, or click.

## Token Object

```json
{
  "id": 1,
  "key": "uia:2f92db6d2b8a",
  "signature": "button|ok|ok_button|Button|100,200,180,240",
  "type": "button",
  "text": "OK",
  "name": "OK",
  "source": "uia",
  "rect": {"left": 100, "top": 200, "right": 180, "bottom": 240, "width": 80, "height": 40},
  "center": {"x": 140, "y": 220},
  "confidence": 1.0,
  "clickable": true,
  "enabled": true,
  "visible": true,
  "bounds_valid": true,
  "score": 0.95,
  "metadata": {}
}
```

## Fields

- `id`: Stable within one tokenize result; still accepted by `click-token <id>`.
- `key`: Stable token key derived from normalized token content. Agents should prefer `key` or queries over raw coordinates.
- `signature`: Dedupe signature used to identify equivalent tokens across sources or repeated UIA entries.
- `type`: UI element type such as `window`, `button`, `edit`, `text`, or `control`.
- `text`: Human-visible text when available.
- `name`: UI Automation name when available.
- `source`: Token source, one of `active_window`, `uia`, or `ocr`.
- `rect`: Absolute screen rectangle in pixels.
- `center`: Absolute screen coordinate used by click commands.
- `confidence`: Source confidence normalized to `0.0` through `1.0`.
- `clickable`: Whether WinCtl considers the token safe to click by center point.
- `enabled`: Whether the source reports or assumes the control is enabled.
- `visible`: Whether the source reports or assumes the control is visible.
- `bounds_valid`: Whether the token has positive width/height bounds.
- `score`: Agent-facing reliability score from `0.0` through `1.0`.
- `metadata`: Source-specific details such as `hwnd`, `process_name`, `automation_id`, or `class_name`.

## Compact Token

Compact output keeps the fields most useful for agent decision-making:

```json
{
  "id": 1,
  "key": "uia:2f92db6d2b8a",
  "source": "uia",
  "type": "button",
  "text": "OK",
  "name": "OK",
  "center": {"x": 140, "y": 220},
  "clickable": true,
  "score": 0.95
}
```

## Query Semantics

`tokens`, `resolve-token`, and `click-token` share the same query fields:

```powershell
python -m winctl resolve-token --text "OK" --match exact --source uia --type button
python -m winctl click-token --key "uia:2f92db6d2b8a" --dry-run
python -m winctl tokens --text "^OK" --match regex --min-confidence 0.8 --sort score
```

Supported match modes are `contains`, `exact`, and `regex`.

## Coordinates

All `rect` and `center` values are absolute screen coordinates, including in `--active-window-only` mode.
