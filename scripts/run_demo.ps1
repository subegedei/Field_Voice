param([ValidateSet(1, 2, 3)][int]$Number = 1)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PWD '.python'
$env:PYTHONUTF8 = '1'
uv run --offline python scripts/demo.py $Number
exit $LASTEXITCODE
