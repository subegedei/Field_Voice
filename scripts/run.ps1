param([string]$Mode = 'full_mock', [switch]$Headless)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PWD '.python'
$env:PYTHONUTF8 = '1'
$runArgs = @('run', '--offline')
if ($Mode -ne 'full_mock') { $runArgs += @('--extra', 'ai') }
$runArgs += @('python', '-m', 'fieldvoice', '--mode', $Mode)
if ($Mode -eq 'hardware_demo') { $runArgs += @('--config', 'config/production.yaml') }
if ($Headless) { $runArgs += '--headless' }
uv @runArgs
exit $LASTEXITCODE
