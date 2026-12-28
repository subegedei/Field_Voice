param (
    [Parameter(Mandatory)]
    [string]$From
)

$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $From).Path
$destination = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
if ($source -eq $destination) {
    throw 'The source must be the existing installation, outside this demo folder.'
}

$names = @('.env', 'fieldvoice-settings.yaml')
foreach ($name in $names) {
    if (-not (Test-Path -LiteralPath (Join-Path $source $name) -PathType Leaf)) {
        throw "Existing installation is missing $name."
    }
}
foreach ($name in $names) {
    $target = Join-Path $destination $name
    if (Test-Path -LiteralPath $target) {
        Write-Output "Retained existing $name in demo folder."
        continue
    }
    [IO.File]::Copy((Join-Path $source $name), $target, $false)
    Write-Output "Copied $name into demo folder."
}
