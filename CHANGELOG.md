# Changelog

## 0.7.0-alpha

- Added window capture backends for background observation: `printwindow`, `bitblt`, and `auto` fallback.
- Added `compat-window` diagnostics for capture, UIA pattern, and background action readiness.
- Added background action `--after` evidence capture without focusing or moving the mouse.
- Extended MCP with `compat_window`, capture backend options, and background action after-evidence parameters.
- Hardened `trace doctor` to flag successful background actions that lack after evidence.
- Added compatibility workflow docs, examples, and non-interactive tests.

## 0.6.0-alpha

- Added background-first capability schema for tokens and action results.
- Added window-scoped `observe-window`, `inspect-window`, and `tokenize --background --title/--hwnd`.
- Added UIA-first background actions: `invoke-token`, `set-token-text`, `select-token`, and `scroll-token`.
- Blocked foreground mouse/keyboard/focus actions by default unless `--allow-foreground` is explicit.
- Updated MCP defaults to background-only/safe behavior and added background token tools.
- Enhanced `trace doctor` to detect unauthorized foreground actions, missing target windows, and requires-foreground cases.
- Hardened JSON stdout for UTF-8 Windows output and unusual UI text.
- Added background-control docs, examples, and non-interactive tests.

## 0.5.0-alpha

- Added stable token `key`, `signature`, `score`, `enabled`, `visible`, and `bounds_valid` fields.
- Added token dedupe and normalized scoring during `tokenize`.
- Added `resolve-token` for non-destructive token query resolution.
- Added token query match modes, confidence filtering, limits, and sort options.
- Aligned MCP wrappers with CLI token query parameters and safe dry-run defaults.
- Added trace/session/request metadata to action results and action logs.
- Added `trace doctor` for guard, trace_id, failure, and after-screenshot audit checks.
- Updated docs, examples, and non-interactive tests for the Codex-first workflow.

## 0.4.0-alpha

- Added trace commands for listing, showing, and exporting action logs.
- Added MCP server entry point with graceful dependency errors.
- Added MCP wrappers for observe, tokenize, tokens, click-token, text input, hotkeys, and waits.
- Added MCP and trace documentation and examples.

## 0.3.0-alpha

- Added `tokens` for listing and filtering saved tokens.
- Added token query support to `click-token` with `--text`, `--name`, `--source`, `--type`, and `--first`.
- Added compact token output for `tokenize` and `tokens`.
- Added `tokenize --active-window-only` with absolute screen coordinates.
- Added guard audit structures to action results and logs.
- Added token schema and agent policy documentation.

## 0.2.0-alpha

- Added `tokenize` with active-window, optional UIA, and optional OCR token sources.
- Added `click-token` with dry-run, window guards, after-screenshot, and action logging.
- Added `wait-window`, `wait-text`, and `wait-token` JSON commands.
- Added token workflow documentation and examples.

## 0.1.0-alpha

- Initial Windows desktop control CLI.
- Added screenshot, window, mouse, keyboard, clipboard, and launch commands.
- Added optional OCR and UI Automation inspection hooks.
- Added JSON output, action logging, and active-window safety guards.
