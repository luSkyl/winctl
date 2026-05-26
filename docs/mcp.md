# MCP Server

WinCtl can expose its desktop-control primitives through MCP.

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
- `click_token`
- `paste_text`
- `type_text`
- `hotkey`
- `wait_window`
- `wait_token`

Action tools default to safe behavior where possible. Use `expect_title` or `expect_process` for targeted actions.

