$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PWD '.python'
uv sync --extra ai --extra model-setup
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run --offline --extra ai --extra model-setup python scripts/prepare_dialect_model.py
exit $LASTEXITCODE
