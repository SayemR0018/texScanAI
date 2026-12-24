[CmdletBinding()]
param([Parameter(Mandatory)][ValidateSet('Backend','Frontend')][string]$Target)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\env.ps1"
if ($Target -eq 'Backend') {
    if (!(Test-Path -LiteralPath $env:MODAL_CONFIG_PATH) -and !($env:MODAL_TOKEN_ID -and $env:MODAL_TOKEN_SECRET)) {
        throw 'Sign in locally to Modal and confirm workspace, settings secret and budget first.'
    }
    & '.\.venv\Scripts\python.exe' -B -m scripts.release_tasks stage
    if ($LASTEXITCODE -ne 0) { throw 'Release verification failed.' }
    & '.\.venv\Scripts\modal.exe' deploy 'deploy\modal_app.py'
} else {
    $Origin = [Uri]$env:VITE_API_BASE_URL
    if (!$Origin.IsAbsoluteUri -or $Origin.Scheme -ne 'https' -or $Origin.UserInfo -or
        $Origin.GetLeftPart([UriPartial]::Authority) -ne $env:VITE_API_BASE_URL) {
        throw 'Set VITE_API_BASE_URL to the bare HTTPS API origin, without credentials or trailing slash.'
    }
    Push-Location -LiteralPath '.\frontend'
    try {
        & 'npm.cmd' run lint
        if ($LASTEXITCODE -ne 0) { throw 'Lint failed.' }
        & 'npm.cmd' run build
        if ($LASTEXITCODE -ne 0) { throw 'Build failed.' }
        & 'npm.cmd' exec --yes '--package=vercel@69.6.0' -- vercel deploy dist --prod
    } finally {
        Pop-Location
    }
}
if ($LASTEXITCODE -ne 0) { throw 'Deployment failed. Inspect the provider status before retrying.' }
