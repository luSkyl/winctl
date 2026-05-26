# Token Workflow

Use background tokens when you want the agent to operate UI elements without raw coordinates or mouse movement.

```powershell
cd E:\javaProject\winctl
python -m winctl compat-window --title "Target App"
python -m winctl observe-window --title "Target App" --background
python -m winctl tokenize --title "Target App" --background --compact --capture-backend auto
python -m winctl tokens --compact --sort score
python -m winctl resolve-token --text "OK" --match exact
python -m winctl invoke-token --text "OK" --match exact --dry-run
python -m winctl invoke-token --text "OK" --match exact --after
python -m winctl trace doctor
```

If `invoke-token` returns `requires_foreground: true`, do not silently click. Ask before using `click-token --allow-foreground`.
