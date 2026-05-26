# Background Control

WinCtl v0.7 is background-first. It prefers UI Automation and window-scoped inspection over global mouse, keyboard, focus, or z-order changes.

## Principles

- Do not move the mouse by default.
- Do not type through the global keyboard by default.
- Do not focus or foreground windows by default.
- Do not silently fall back from background control to foreground clicks.
- Return `requires_foreground: true` when a target cannot be controlled in the background.

## Window-Scoped Observation

```powershell
python -m winctl observe-window --title "Notepad" --background --capture-backend auto
python -m winctl inspect-window --title "Notepad"
python -m winctl tokenize --title "Notepad" --background --compact --capture-backend auto
python -m winctl compat-window --title "Notepad"
```

These commands resolve a target window and avoid focusing it.

## Capture Backends

- `printwindow`: Uses the Windows `PrintWindow` API. It does not focus or raise the window, and can work when the target is covered. Some apps return blank or fail.
- `bitblt`: Captures the target rectangle from the current desktop. It is safe and does not focus, but can include occlusion.
- `auto`: Tries `printwindow` first, then falls back to `bitblt` with diagnostics unless `--no-fallback` is set.


## Background Token Actions

```powershell
python -m winctl invoke-token --text "OK" --dry-run
python -m winctl invoke-token --text "OK" --after
python -m winctl set-token-text --type edit "hello" --dry-run
python -m winctl select-token --text "Choice" --dry-run
python -m winctl scroll-token --text "List" --amount -5 --dry-run
```

Background actions use UIA patterns when available:

- `InvokePattern` -> `invoke-token`
- `ValuePattern` -> `set-token-text`
- `SelectionItemPattern` -> `select-token`
- `ScrollPattern` -> `scroll-token`

If a token lacks the required pattern, WinCtl returns a JSON error with `requires_foreground: true` instead of clicking.

If `--expect-title` or `--expect-process` is provided, background token actions validate the token's target window, not the currently active foreground window.

## Foreground Actions

The following commands are foreground actions and are blocked by default for real execution:

- `focus`
- `click`
- `move`
- `type`
- `paste`
- `hotkey`
- `key`
- `scroll`
- `click-token`
- `click-text`

Use `--dry-run` first. To really execute a foreground action, pass `--allow-foreground` explicitly.

## MCP Defaults

MCP tools default to safe behavior:

- `background_only=true`
- `allow_foreground=false`
- `dry_run=true` where applicable

Foreground execution is not allowed unless explicitly requested.
