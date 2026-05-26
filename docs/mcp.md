# MCP Server

WinCtl can expose its desktop-control primitives through MCP for Codex-first desktop workflows.

## Install

```powershell
python -m pip install -e .[mcp]
```

## Run

```powershell
python -m winctl.mcp
```

If the MCP SDK is not installed, WinCtl exits with a concise installation hint.

## Tools

- `observe`
- `tokenize`
- `compat_window`
- `tokens`
- `resolve_token`
- `click_token`
- `scroll_token`
- `select_token`
- `set_token_text`
- `invoke_token`
- `paste_text`
- `type_text`
- `hotkey`
- `wait_window`
- `wait_token`

## Token Tool Alignment

MCP token tools intentionally mirror the CLI query model:

- `tokens_path`
- `id` / `token_id`
- `key`
- `text`
- `name`
- `source`
- `type`
- `clickable`
- `first`
- `case_sensitive`
- `match_mode`
- `min_confidence`
- `sort`
- `compact`

Action tools including `click_token`, `invoke_token`, `set_token_text`, `select_token`, and `scroll_token` support `expect_title`, `expect_process`, and `dry_run` where applicable.

## Safety Defaults

Action tools default to safe behavior where possible. Background token tools use UIA patterns. Foreground-capable tools such as `click_token`, `paste_text`, `type_text`, and `hotkey` default to `dry_run=true` and block real execution unless `allow_foreground=true`. Use `expect_title` or `expect_process` before non-dry-run actions.

Action tool responses include `trace_id`, `session_id`, `guard`, `target_window`, and optional `after` evidence so an agent can audit what it intended to do before continuing. `tokenize` and `compat_window` accept capture backend options; background token actions accept `after`, `after_backend`, and `allow_after_fallback`.
