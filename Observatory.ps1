[CmdletBinding()]
param([ValidateSet('show','verify','replay','test','compare')][string]$Action='show',[string]$InputFile)
$ErrorActionPreference='Stop'
$python='C:\Python315\python.exe'
if (!(Test-Path -LiteralPath $python)) { $python=(Get-Command python -CommandType Application).Source }
if ($Action -eq 'compare') {
    if (!$InputFile) { throw 'compare requires -InputFile <JSON path>' }
    $InputFile=(Resolve-Path -LiteralPath $InputFile).ProviderPath
} elseif ($InputFile) { throw '-InputFile applies to compare' }
Push-Location -LiteralPath $PSScriptRoot
try {
    if ($Action -eq 'test') {
        & $python -I -B -X utf8 tests/test_science.py -v
    } elseif ($Action -eq 'compare') {
        & $python -I -B -X utf8 observatory.py compare --input $InputFile
    } else {
        & $python -I -B -X utf8 observatory.py $Action
    }
    $code=$LASTEXITCODE
} finally {
    Pop-Location
}
exit $code
