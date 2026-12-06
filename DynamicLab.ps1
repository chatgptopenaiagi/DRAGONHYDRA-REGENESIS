[CmdletBinding()]
param([ValidateSet('show','test','verify','issue','score','replay')][string]$Action='show')
$ErrorActionPreference='Stop'
$py='C:\Python315\python.exe'
Push-Location -LiteralPath $PSScriptRoot
try {
    if ($Action -eq 'test') {
        & $py -I -B -X utf8 research/dpal/test_lab.py -v
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
        & $py -I -B -X utf8 research/dpal/test_analysis.py -v
    } else {
        & $py -I -B -X utf8 research/dpal/lab.py $Action
    }
    $code=$LASTEXITCODE
} finally { Pop-Location }
exit $code
