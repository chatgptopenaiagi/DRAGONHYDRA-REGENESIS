[CmdletBinding()]
param([ValidateSet('gui','gui-smoke','status','test','verify','experiment','live','mcp','copilot','prior-tests','gaussian','gaussian-offline')][string]$Action='gui')
$ErrorActionPreference='Stop'
$root='C:\xampp\DRAGONHYDRA-REGENESIS'
if ($PSScriptRoot -ne $root) { throw 'Unexpected Commander workspace' }
foreach ($path in @('C:\xampp',$root,"$root\research","$root\research\commander","$root\research\commander\command.py")) {
    if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected project reparse point'}
}
$py='C:\Users\Administrator\anaconda3\python.exe'
Push-Location -LiteralPath $root
try {
    & $py -I -B -X utf8 "$root\research\commander\command.py" $Action
    $code=$LASTEXITCODE
} finally {Pop-Location}
exit $code
