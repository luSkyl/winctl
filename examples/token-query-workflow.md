# Token Query Workflow

This workflow avoids raw coordinates by using stable token keys and background query resolution.

```powershell
cd E:\javaProject\winctl
python -m winctl observe-window --title "Target App" --background
python -m winctl tokenize --title "Target App" --background --compact
python -m winctl tokens --compact --sort score
python -m winctl resolve-token --text "OK" --match exact --source uia --type button
python -m winctl invoke-token --text "OK" --match exact --source uia --type button --dry-run
python -m winctl trace doctor
```

If the token lacks a UIA pattern, WinCtl returns `requires_foreground: true`. Do not silently fallback to mouse clicks.
