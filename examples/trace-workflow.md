# Trace Workflow

```powershell
cd E:\javaProject\winctl
python -m winctl trace list
python -m winctl trace show --limit 5
python -m winctl trace doctor
python -m winctl trace export --output runs\trace.json
```

Use trace output to review what an agent did, which guard/window/token it used, and whether actions are missing `trace_id`, guard, or `--after` evidence.
