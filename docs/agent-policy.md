# Agent Policy

WinCtl is a tool layer. The agent remains responsible for planning, risk assessment, and verification.

## Default Workflow

1. `observe` or `observe-window --capture-backend auto`
2. `compat-window --title "..."` for unknown apps
3. `tokenize --compact --background --capture-backend auto`
4. `tokens --compact --clickable --sort score`
5. `resolve-token --text "..." --match exact`
6. `invoke-token --text "..." --dry-run`
7. `invoke-token --text "..." --after` only for low-risk UIA actions
8. Use foreground `click-token --allow-foreground` only after explicit approval
9. `trace doctor`
10. `observe`

## Allowed Without Extra Confirmation

- Observing the screen or a scoped window.
- Listing windows, tokens, traces, and diagnostics.
- Resolving tokens or running `--dry-run` action previews.
- Waiting for windows, text, or tokens.
- Invoking low-risk UIA controls after dry-run or clear token identification.

## Must Ask the User First

- Sending messages or email.
- Deleting files or records.
- Installing software.
- Changing system/security settings.
- Entering passwords, 2FA codes, payment details, or recovery keys.
- Confirming purchases, transfers, account changes, or irreversible actions.

## Guard Rules

- Use `--expect-title` or `--expect-process` for every action targeting a specific app.
- Prefer token keys or token queries over raw coordinates.
- Use `resolve-token` before `invoke-token` or foreground `click-token` when a query may be ambiguous.
- Do not silently fallback from background actions to foreground mouse/keyboard actions.
- Prefer UIA tokens over OCR tokens when both are available.
- Re-observe after actions that change UI state.

