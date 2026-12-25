[CmdletBinding()]
param([switch]$Check, [switch]$Test, [switch]$Record)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\env.ps1"
$Options = @()
if ($Check) { $Options += '--check' }
if ($Test) { $Options += '--test' }
if ($Record) { $Options += '--record' }
if (!(Test-Path -LiteralPath '.\.venv\Scripts\python.exe')) { throw 'Run scripts\setup_windows.ps1 first.' }
& '.\.venv\Scripts\python.exe' -B -m scripts.run_local @Options
exit $LASTEXITCODE
