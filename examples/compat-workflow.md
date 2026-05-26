# Compatibility Workflow

```powershell
cd E:\javaProject\winctl
python -m winctl compat-window --title "Notepad"
python -m winctl observe-window --title "Notepad" --capture-backend auto
python -m winctl tokenize --title "Notepad" --background --compact --capture-backend auto
python -m winctl tokens --compact --sort score
python -m winctl resolve-token --text "OK" --match exact --source uia
python -m winctl invoke-token --text "OK" --match exact --dry-run
python -m winctl invoke-token --text "OK" --match exact --after
python -m winctl trace doctor
```

If capture falls back to `bitblt`, the screenshot is still non-foreground but may include occlusion. If UIA patterns are missing, do not silently fall back to mouse clicks.
