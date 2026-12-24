[CmdletBinding()]
param([switch]$ML, [switch]$Cuda, [switch]$Browser)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\env.ps1"
if ($Cuda -and -not $ML) { throw 'Use -ML -Cuda for the training environment.' }
function Invoke-Checked {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE" }
}
if (!(Test-Path -LiteralPath '.\.venv\Scripts\python.exe')) {
    Invoke-Checked 'py.exe' @('-3.12', '-m', 'venv', '.venv')
}
$Python = "$ProjectRoot\.venv\Scripts\python.exe"
Invoke-Checked $Python @('-c', 'import sys; assert sys.prefix != sys.base_prefix and sys.version_info[:2] == (3,12)')
$NodeVersion = 'v' + (Get-Content -LiteralPath '.\.nvmrc' -Raw).Trim()
if (!(Get-Command node.exe -ErrorAction SilentlyContinue) -or (& node.exe --version) -ne $NodeVersion) {
    $Name = "node-$NodeVersion-win-x64.zip"
    $Url = "https://nodejs.org/dist/$NodeVersion"
    Invoke-Checked 'curl.exe' @('-fsSL', '--retry', '2', '-o', "$Cache\$Name", "$Url/$Name")
    Invoke-Checked 'curl.exe' @('-fsSL', '--retry', '2', '-o', "$Cache\node-sums.txt", "$Url/SHASUMS256.txt")
    $Lines = Get-Content -LiteralPath "$Cache\node-sums.txt"
    $Match = @($Lines | Where-Object { ($_ -split '\s+')[-1] -eq $Name })
    $Actual = (Get-FileHash -Algorithm SHA256 -LiteralPath "$Cache\$Name").Hash
    if ($Match.Count -ne 1 -or ($Match[0] -split '\s+')[0] -ne $Actual) { throw 'Node digest mismatch' }
    Invoke-Checked $Python @('-m', 'zipfile', '-e', "$Cache\$Name", $Cache)
}
if ((& node.exe --version) -ne $NodeVersion) { throw "Expected Node $NodeVersion" }
$Requirements = 'requirements.txt'
if ($ML) {
    $Index = if ($Cuda) { 'cu128' } else { 'cpu' }
    Invoke-Checked $Python @('-m', 'pip', 'install', '--index-url', "https://download.pytorch.org/whl/$Index", '-r', 'requirements-torch.txt')
    $Requirements = 'requirements-dev.txt'
}
Invoke-Checked $Python @('-m', 'pip', 'install', '-r', $Requirements)
Invoke-Checked $Python @('-m', 'pip', 'check')
Invoke-Checked 'npm.cmd' @('--prefix', 'frontend', 'ci', '--prefer-offline', '--no-audit', '--no-fund')
if ($Browser) {
    Invoke-Checked 'node.exe' @('frontend\node_modules\playwright\cli.js', 'install', 'chromium')
}
Invoke-Checked 'npm.cmd' @('--prefix', 'frontend', 'run', 'build')
Write-Host 'Local dependencies ready. Inference also requires both digest-matched exports in deploy\models.'
