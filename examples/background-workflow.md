# Background Workflow

```powershell
cd E:\javaProject\winctl
python -m winctl compat-window --title "Notepad"
python -m winctl observe-window --title "Notepad" --background --capture-backend auto
python -m winctl inspect-window --title "Notepad"
python -m winctl tokenize --title "Notepad" --background --compact --capture-backend auto
python -m winctl tokens --compact --sort score
python -m winctl resolve-token --text "OK" --match exact
python -m winctl invoke-token --text "OK" --match exact --dry-run
python -m winctl invoke-token --text "OK" --match exact --after
python -m winctl trace doctor
```

If `invoke-token` returns `requires_foreground: true`, do not silently click. Either use a more specific UIA/API path or ask before using foreground actions with `--allow-foreground`.
