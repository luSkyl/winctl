# Agent Policy

WinCtl is a tool layer. The agent remains responsible for planning, risk assessment, and verification.

## Default Workflow

1. `observe`
2. `tokenize --compact --active-window-only`
3. `tokens --compact --clickable --sort score`
4. `resolve-token --text "..." --match exact`
5. `click-token --text "..." --dry-run`
6. `click-token --text "..." --expect-title "Target" --after`
7. `trace doctor`
8. `observe`

## Allowed Without Extra Confirmation

- Observing the screen.
- Listing windows or tokens.
- Focusing a non-sensitive app.
- Typing into clearly identified low-risk windows with `--expect-title` or `--expect-process`.
- Clicking low-risk UI controls after dry-run or clear token identification.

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
- Use `resolve-token` before `click-token` when a query may be ambiguous.
- Prefer UIA tokens over OCR tokens when both are available.
- Re-observe after actions that change UI state.

