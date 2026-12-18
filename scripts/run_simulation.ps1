$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'run.ps1') -Mode full_mock -Headless
exit $LASTEXITCODE
