# Trace

WinCtl records desktop actions to `runs/actions.jsonl`.

## Commands

```powershell
python -m winctl trace list
python -m winctl trace show --limit 20
python -m winctl trace export --output runs/trace.json
```

Trace commands are read-only. They do not observe, click, type, or change the desktop.

## Log Compatibility

Trace readers support existing JSONL entries. Invalid lines are returned as diagnostic entries instead of crashing.

