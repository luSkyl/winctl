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
- `tokens`
- `resolve_token`
- `click_token`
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

`click_token` also supports `expect_title`, `expect_process`, and `dry_run`.

## Safety Defaults

Action tools default to safe behavior where possible. `click_token`, `paste_text`, `type_text`, and `hotkey` default to `dry_run=true`. Use `expect_title` or `expect_process` before non-dry-run actions.

Action tool responses include `trace_id`, `session_id`, `guard`, and `target_window` so an agent can audit what it intended to do before continuing.
