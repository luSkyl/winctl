# Agent Policy

WinCtl is a tool layer. The agent remains responsible for planning, risk assessment, and verification.

## Default Workflow

1. `observe`
2. `tokenize --compact --background`
3. `tokens --compact --clickable --sort score`
4. `resolve-token --text "..." --match exact`
5. `invoke-token --text "..." --dry-run`
6. Use foreground `click-token --allow-foreground` only after explicit approval
7. `trace doctor`
8. `observe`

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

