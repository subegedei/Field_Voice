param([string]$Translations)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PWD '.python'
$env:PYTHONUTF8 = '1'
$runArgs = @('run', '--offline', '--extra', 'ai', 'python', '-m', 'fieldvoice', '--tts-demo')
if ($Translations) { $runArgs += @('--translations', $Translations) }
uv @runArgs
exit $LASTEXITCODE
