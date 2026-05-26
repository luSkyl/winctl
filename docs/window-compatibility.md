# Window Compatibility

WinCtl v0.7 adds a compatibility workflow for deciding whether an app can be controlled without foreground mouse or keyboard actions.

## Command

```powershell
python -m winctl compat-window --title "Notepad"
python -m winctl compat-window --hwnd 123456 --capture-backend printwindow --no-fallback
python -m winctl compat-window --title "Browser" --no-screenshot
```

`compat-window` is read-only. It does not focus, raise, move, click, type, or scroll.

## Output

The JSON report includes:

- `window`: Resolved target window metadata.
- `capture`: Background capture result or failure diagnostics.
- `uia`: UI Automation availability, control counts, pattern counts, and action counts.
- `background`: Agent-facing readiness summary.
- `recommendations`: Practical next steps for the agent.

## Capture Backends

- `printwindow`: Best effort background capture through Windows `PrintWindow`.
- `bitblt`: Safe screen-region capture; may be occluded.
- `auto`: Try `printwindow`, fall back to `bitblt` unless fallback is disabled.

## Decision Rule

Prefer this sequence for unknown apps:

1. `compat-window --title "..."`
2. `tokenize --title "..." --background --compact`
3. `resolve-token --text "..." --match exact`
4. `invoke-token --text "..." --dry-run`
5. `invoke-token --text "..." --after` only for low-risk UIA actions.

If `compat-window` reports no UIA action patterns, expect background actions to return `requires_foreground: true`.
