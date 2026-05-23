# Token Schema

WinCtl tokens represent screen elements that an agent may inspect or click.

## Token Object

```json
{
  "id": 1,
  "type": "button",
  "text": "OK",
  "name": "OK",
  "source": "uia",
  "rect": {"left": 100, "top": 200, "right": 180, "bottom": 240, "width": 80, "height": 40},
  "center": {"x": 140, "y": 220},
  "confidence": 1.0,
  "clickable": true,
  "metadata": {}
}
```

## Fields

- `id`: Stable within one tokenize result; used by `click-token <id>`.
- `type`: UI element type such as `window`, `button`, `edit`, `text`, or `control`.
- `text`: Human-visible text when available.
- `name`: UI Automation name when available.
- `source`: Token source, one of `active_window`, `uia`, or `ocr`.
- `rect`: Absolute screen rectangle in pixels.
- `center`: Absolute screen coordinate used by click commands.
- `confidence`: Source confidence. UIA and active-window tokens use `1.0`; OCR may vary.
- `clickable`: Whether WinCtl considers the token safe to click by center point.
- `metadata`: Source-specific details such as `hwnd`, `process_name`, `automation_id`, or `class_name`.

## Compact Token

Compact output keeps only the fields most useful for agent decision-making:

```json
{
  "id": 1,
  "source": "uia",
  "type": "button",
  "text": "OK",
  "name": "OK",
  "center": {"x": 140, "y": 220},
  "clickable": true
}
```

## Coordinates

All `rect` and `center` values are absolute screen coordinates, including in `--active-window-only` mode.

