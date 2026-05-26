# Token Query Workflow

This workflow avoids raw coordinates by using stable token keys and query resolution.

```powershell
cd E:\javaProject\winctl
python -m winctl observe
python -m winctl tokenize --compact --active-window-only
python -m winctl tokens --compact --clickable --sort score
python -m winctl resolve-token --text "OK" --match exact --source uia --type button
python -m winctl click-token --text "OK" --match exact --source uia --type button --dry-run
python -m winctl click-token --text "OK" --match exact --source uia --type button --expect-title "Target App" --after
python -m winctl trace doctor
python -m winctl observe
```

If a query matches multiple tokens, narrow it:

```powershell
python -m winctl resolve-token --text "OK" --source uia --type button --compact
```

Or explicitly accept the first match:

```powershell
python -m winctl click-token --text "OK" --first --dry-run
```
