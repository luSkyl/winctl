# Token Workflow

Use tokens when you want the agent to operate UI elements instead of raw coordinates.

```powershell
cd E:\javaProject\winctl
python -m winctl observe
python -m winctl tokenize
python -m winctl click-token 1 --dry-run
python -m winctl click-token 1 --expect-title "Target App" --after
python -m winctl observe
```

Recommended order:

1. Observe the screen.
2. Generate tokens.
3. Dry-run the token click.
4. Execute with `--expect-title` or `--expect-process`.
5. Verify with `observe` or `--after`.

If optional OCR/UIA dependencies are unavailable, `tokenize` still returns an active-window token and diagnostics.

