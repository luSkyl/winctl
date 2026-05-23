# WinCtl Agent Protocol

WinCtl is a Windows DesktopCtl-like tool layer. The assistant remains the planner; WinCtl only observes the screen and performs desktop actions.

## Desktop Control Rules

- Observe before acting with `python -m winctl observe`.
- Prefer text/control selectors (`find-text`, `click-text`, `inspect`) over raw coordinates when reliable.
- Scope work to the intended window whenever possible with `active-window`, `windows`, and `focus`.
- Verify after every action by observing again or using `--after`.
- Stop and ask before destructive actions, payments, account changes, sending messages, deleting files, installing software, permission prompts, password entry, or 2FA.
- Do not run unattended high-risk workflows.
- Keep major desktop actions visible in the conversation summary.

## Development Rules

- Keep the CLI JSON-first and scriptable.
- Do not make base screenshot, mouse, keyboard, or window commands depend on OCR extras.
- Fail gracefully when optional dependencies (`pytesseract`, `pywinauto`) are unavailable.
- Prefer simple Windows API calls for MVP reliability.
