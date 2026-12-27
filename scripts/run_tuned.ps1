param([string[]]$FieldVoiceArgs = @())

$ErrorActionPreference = 'Stop'
$previousModel = $env:STT_MODEL_SIZE
$previousDevice = $env:STT_DEVICE
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    $env:STT_MODEL_SIZE = 'models/whisper-small-fieldvoice-phone111-ct2-int8'
    $env:STT_DEVICE = 'cpu'
    & .\.venv\Scripts\python.exe -m fieldvoice --config config/dialect_tuned.yaml @FieldVoiceArgs
    $result = $LASTEXITCODE
} finally {
    $env:STT_MODEL_SIZE = $previousModel
    $env:STT_DEVICE = $previousDevice
    Pop-Location
}
exit $result
