# Dot-source from PowerShell. These are process settings only.
$ProjectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $ProjectRoot
$Cache = Join-Path $ProjectRoot '.cache'
foreach ($folder in '.cache\tmp', 'ml\runs', 'ml\checkpoints', 'ml\datasets\raw', 'deploy\models') {
    [void][IO.Directory]::CreateDirectory((Join-Path $ProjectRoot $folder))
}
$env:Path = "$ProjectRoot\.venv\Scripts;$Cache\node-v26.15.1-win-x64;$Cache\make\tools\install\bin;$env:Path"
$env:TEMP = "$Cache\tmp"
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = $ProjectRoot
$env:PYTHONNOUSERSITE = '1'
$env:UV_CACHE_DIR = "$Cache\uv"
$env:PIP_CACHE_DIR = "$Cache\pip"
$env:PIP_DISABLE_PIP_VERSION_CHECK = '1'
$env:npm_config_cache = "$Cache\npm"
$env:PLAYWRIGHT_BROWSERS_PATH = "$Cache\browsers"
$env:YOLO_CONFIG_DIR = "$Cache\yolo"
$env:TORCH_HOME = "$Cache\torch"
$env:MPLCONFIGDIR = "$Cache\mpl"
$env:JUPYTER_CONFIG_DIR = "$Cache\jupyter"
$env:MODAL_CONFIG_PATH = "$ProjectRoot\.modal.toml"
$env:CUBLAS_WORKSPACE_CONFIG = ':4096:8'
