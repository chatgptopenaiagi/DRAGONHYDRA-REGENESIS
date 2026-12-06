[CmdletBinding()]
param([ValidateSet('gui','reference','database','science','ssms','replay','verify','test','gui-smoke','mcp-smoke','credentials','gpu-viewer')][string]$Action='gui')
$ErrorActionPreference='Stop'
$py='C:\Users\Administrator\anaconda3\python.exe'
if($Action -in @('reference','verify') -or !(Test-Path -LiteralPath $py)){$py='C:\Python315\python.exe'}
if(!(Test-Path -LiteralPath $py)){$py=(Get-Command python -ErrorAction Stop).Source}
Push-Location -LiteralPath $PSScriptRoot
try{& $py -I -B -X utf8 (Join-Path $PSScriptRoot 'research\fusion\entry.py') $Action;$code=$LASTEXITCODE}finally{Pop-Location}
exit $code
