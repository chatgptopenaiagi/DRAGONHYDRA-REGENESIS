[CmdletBinding()]
param([ValidateSet('show','build','test','vault-test','smoke')][string]$Action='show')
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$src=Join-Path $root 'optional\provider-center'
$build=Join-Path $src '.tmp'
foreach($dir in @($root,$src,$build)){
    if ((Test-Path -LiteralPath $dir) -and ((Get-Item -LiteralPath $dir -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw 'Unexpected project reparse point'}
}
[IO.Directory]::CreateDirectory($build) | Out-Null
$compiler=Join-Path $env:windir 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$mode=if ($Action -eq 'show') {'winexe'} else {'exe'}
$binary=Join-Path $build ("center-"+[guid]::NewGuid().ToString('N')+'.exe')
$sources=@('Catalog.cs','Center.cs','Vault.cs','Desktop.cs','Checks.cs') | ForEach-Object {Join-Path $src $_}
$priorTemp=$env:TEMP
$priorTmp=$env:TMP
try {
    $env:TEMP=$build
    $env:TMP=$build
    & $compiler /nologo /warnaserror+ /codepage:65001 "/target:$mode" "/out:$binary" /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll $sources
    if ($LASTEXITCODE) {exit $LASTEXITCODE}
    if ($Action -eq 'build') {Write-Output "Compiled $binary";exit 0}
    if ($Action -eq 'show') {
        $ui=Start-Process -FilePath $binary -PassThru
        $ui.WaitForExit()
        exit $ui.ExitCode
    }
    if ($Action -eq 'smoke') {
        & $binary --smoke (Join-Path $build 'synthetic-ui.png')
    } else {
        & $binary "--$Action"
    }
    exit $LASTEXITCODE
} finally {
    $env:TEMP=$priorTemp
    $env:TMP=$priorTmp
    if ($Action -ne 'build' -and (Test-Path -LiteralPath $binary)) {Remove-Item -LiteralPath $binary}
}
