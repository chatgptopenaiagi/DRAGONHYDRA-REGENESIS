[CmdletBinding()]
param([ValidateSet('show','capture','import','issue','reconcile','cycle','verify','export','oracles','test','gui','gui-smoke')][string]$Action='show',
      [ValidateSet('bl1','bl2')][string]$League,[string]$InputFile)
$ErrorActionPreference='Stop'
$py='C:\Python315\python.exe'
Push-Location -LiteralPath $PSScriptRoot
try {
    if ($Action -eq 'test') {
        & $py -I -B -X utf8 -m unittest discover -s research/pfo -p test_pfo.py -v
    } else {
        $parameters=@('research/pfo/run.py',$Action)
        if ($League) {$parameters+=@('--league',$League)}
        if ($InputFile) {$parameters+=@('--input',(Resolve-Path -LiteralPath $InputFile).ProviderPath)}
        & $py -I -B -X utf8 @parameters
    }
    $code=$LASTEXITCODE
} finally {Pop-Location}
exit $code
