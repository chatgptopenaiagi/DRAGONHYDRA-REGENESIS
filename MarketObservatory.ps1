$ErrorActionPreference = 'Stop'
$python = 'C:\Python315\python.exe'
if (!(Test-Path -LiteralPath $python)) { $python = (Get-Command python -CommandType Application).Source }
& $python -I -B -X utf8 (Join-Path $PSScriptRoot 'research/markets/cli.py') @args
exit $LASTEXITCODE
