# Token Workflow

Use tokens when you want the agent to operate UI elements instead of raw coordinates.

```powershell
cd E:\javaProject\winctl
python -m winctl observe
python -m winctl tokenize --compact --active-window-only
python -m winctl tokens --compact --clickable --sort score
python -m winctl resolve-token --text "OK" --match exact
python -m winctl click-token --text "OK" --match exact --dry-run
python -m winctl click-token --text "OK" --match exact --expect-title "Target App" --after
python -m winctl trace doctor
python -m winctl observe
```

Recommended order:

1. Observe the screen.
2. Generate compact active-window tokens.
3. Resolve the token query without acting.
4. Dry-run the token click.
5. Execute with `--expect-title` or `--expect-process`.
6. Verify with `observe`, `--after`, and `trace doctor`.

If optional OCR/UIA dependencies are unavailable, `tokenize` still returns an active-window token and diagnostics.
