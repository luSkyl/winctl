# Trace

WinCtl records desktop actions to `runs/actions.jsonl`.

## Commands

```powershell
python -m winctl trace list
python -m winctl trace show --limit 20
python -m winctl trace export --output runs/trace.json
python -m winctl trace doctor
```

Trace commands are read-only. They do not observe, click, type, or change the desktop.

## v0.5 Trace Context

Action results and action log entries include:

- `trace_id`: Unique per action result.
- `session_id`: From `WINCTL_SESSION_ID` or `default`.
- `request_id`: Optional future correlation field.
- `tool`: Always `winctl`.
- `source`: Command/tool source.

## Doctor Checks

`trace doctor` audits action logs for:

- Missing `trace_id`.
- Failed action results.
- Missing or failed `guard` audits.
- Missing `--after` evidence for action commands.
- Invalid JSONL lines.

It returns JSON with `summary`, `issues`, and `recommendations`.

## Log Compatibility

Trace readers support existing JSONL entries. Invalid lines are returned as diagnostic entries instead of crashing.
