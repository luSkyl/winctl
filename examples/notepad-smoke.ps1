Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location ..

python -m winctl launch notepad --wait-title Notepad --focus --timeout 5
python -m winctl paste "WinCtl smoke test" --expect-title Notepad --after
python -m winctl observe

