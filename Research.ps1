[CmdletBinding()]
param([ValidateSet('show','verify','test','replay','build')][string]$Action='show')
$ErrorActionPreference='Stop'
$python='C:\Python315\python.exe'
if (!(Test-Path -LiteralPath $python)) { $python=(Get-Command python -CommandType Application).Source }
Push-Location -LiteralPath $PSScriptRoot
try {
    if ($Action -eq 'test') {
        & $python -I -B -X utf8 tests/test_science.py -v
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
        & $python -I -B -X utf8 research/bundesliga/test_research.py -v
    } else {
        & $python -I -B -X utf8 research/bundesliga/run.py $Action
    }
    $code=$LASTEXITCODE
} finally { Pop-Location }
exit $code
