# Token Query Workflow

This workflow avoids raw coordinates by using token queries.

```powershell
cd E:\javaProject\winctl
python -m winctl observe
python -m winctl tokenize --compact --active-window-only
python -m winctl tokens --compact --clickable
python -m winctl click-token --text "OK" --dry-run
python -m winctl click-token --text "OK" --expect-title "Target App" --after
python -m winctl observe
```

If a query matches multiple tokens, narrow it:

```powershell
python -m winctl click-token --source uia --type button --text "OK" --dry-run
```

Or explicitly accept the first match:

```powershell
python -m winctl click-token --text "OK" --first --dry-run
```

