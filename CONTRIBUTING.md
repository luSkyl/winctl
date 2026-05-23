# Contributing to WinCtl

Thanks for helping improve WinCtl.

## Principles

- Keep the CLI JSON-first and scriptable.
- Keep core screen, mouse, keyboard, and window commands independent from optional OCR/UIA extras.
- Preserve safe defaults and the active-window guard workflow.
- Prefer small, testable changes over large refactors.

## Development Workflow

1. Create a focused branch.
2. Make the smallest useful change.
3. Run `python -m compileall src tests`.
4. Run `python -m pytest -q`.
5. If you touched runtime behavior, update README or examples.

## Pull Request Expectations

- Include tests when behavior changes.
- Document new CLI flags and JSON fields.
- Keep optional dependencies optional.
- Avoid adding inline comments unless they clarify non-obvious platform behavior.

