[CmdletBinding()]
param([ValidateSet('show','findings','liverpool','build','smoke','api-smoke','sports-smoke','monks-smoke','liverpool-smoke','science-smoke','replay','test','requests','seal','publish','history','history-import')][string]$Action='show')
$ErrorActionPreference='Stop'
$root='C:\xampp\DRAGONHYDRA-REGENESIS'
if ($PSScriptRoot -ne $root) {throw 'Incorrect project root'}
$dir=Join-Path $root 'optional\odds-observatory'
foreach($path in @('C:\xampp',$root,(Join-Path $root 'optional'),$dir,"$dir\state","$dir\state\webview","$dir\bin","$dir\obj")) {
 if((Test-Path -LiteralPath $path) -and ((Get-Item -Force -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Redirected application directory'}
}
$py='C:\Users\Administrator\anaconda3\python.exe'
$bin="$dir\bin\Release\net10.0-windows\DragonHydra.OddsObservatory.exe"
Push-Location -LiteralPath $dir
try {
 [IO.Directory]::CreateDirectory("$dir\state\temp")|Out-Null
 $env:DOTNET_CLI_HOME="$dir\state\dotnet";$env:NUGET_PACKAGES="$dir\state\nuget";$env:TEMP="$dir\state\temp";$env:TMP=$env:TEMP
 $env:DOTNET_CLI_TELEMETRY_OPTOUT='1';$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1';$env:DOTNET_GENERATE_ASPNET_CERTIFICATE='false';$env:DOTNET_NOLOGO='1';$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
 if($Action -eq 'build' -or ($Action -in @('show','findings','liverpool','smoke','api-smoke','sports-smoke','monks-smoke','liverpool-smoke','science-smoke','history') -and !(Test-Path -LiteralPath $bin))){
   & 'C:\Program Files\dotnet\dotnet.exe' build Observatory.csproj -c Release --disable-build-servers --configfile NuGet.Config -p:UseSharedCompilation=false
   if($LASTEXITCODE){exit $LASTEXITCODE}
 }
 if($Action -eq 'build'){Write-Output $bin;exit 0}
 if($Action -in @('show','findings','liverpool','history')){
   $sid=(Get-Process -Id $PID).SessionId
   $existing=Get-Process -Name 'DragonHydra.OddsObservatory' -ErrorAction SilentlyContinue | Where-Object {$_.SessionId -eq $sid -and $_.Path -eq $bin -and $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -eq 'DragonHydra Odds Observatory'} | Select-Object -First 1
   if($existing){
     Add-Type -Namespace DragonHydra -Name WindowNavigation -MemberDefinition '[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool PostMessage(System.IntPtr hwnd, uint msg, System.IntPtr wparam, System.IntPtr lparam);'
     $page=if($Action -eq 'liverpool'){3}elseif($Action -eq 'findings'){1}elseif($Action -eq 'history'){2}else{0}
     [void][DragonHydra.WindowNavigation]::PostMessage($existing.MainWindowHandle,0x8061,[IntPtr]$page,[IntPtr]::Zero)
     [void](New-Object -ComObject WScript.Shell).AppActivate($existing.Id)
     return
   }
 }
 if($Action -eq 'liverpool'){Start-Process -FilePath $bin -ArgumentList '--liverpool' -WorkingDirectory $dir;exit 0}
 if($Action -eq 'findings'){Start-Process -FilePath $bin -ArgumentList '--findings' -WorkingDirectory $dir;exit 0}
 if($Action -eq 'history'){Start-Process -FilePath $bin -ArgumentList '--history' -WorkingDirectory $dir;exit 0}
 if($Action -eq 'history-import'){& $py -I -B -X utf8 historical/entry.py;exit $LASTEXITCODE}
 if($Action -eq 'show'){Start-Process -FilePath $bin -WorkingDirectory $dir;exit 0}
 if($Action -in @('smoke','api-smoke','sports-smoke','monks-smoke','liverpool-smoke','science-smoke')){$p=Start-Process -FilePath $bin -ArgumentList ('--'+$Action) -WorkingDirectory $dir -PassThru -Wait;if($p.ExitCode){Get-Content "$dir\state\smoke-error.txt" -ErrorAction SilentlyContinue};exit $p.ExitCode}
 if($Action -eq 'publish'){if((Read-Host 'Append this verified edition to both dedicated SQL stores? Type APPEND') -cne 'APPEND'){exit 1};& $py -I -B store.py sync --operator-confirmed;exit $LASTEXITCODE}
 if($Action -eq 'test'){& $py -I -B test_odds.py;exit $LASTEXITCODE}
 & $py -I -B backend.py $Action;exit $LASTEXITCODE
} finally {Pop-Location}
