# Changelog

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
