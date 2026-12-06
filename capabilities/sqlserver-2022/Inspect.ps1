[CmdletBinding()]param()
$ErrorActionPreference='Stop'
$r=[ordered]@{observed_utc=[DateTime]::UtcNow.ToString('o');host_name=[Environment]::MachineName}
$sql='C:\Program Files\Microsoft SQL Server'
$engine="$sql\MSSQL16.MSSQLSERVER\MSSQL"
$as="$sql\MSAS16.MSSQLSERVER\OLAP"
$reg='HKLM:\SOFTWARE\Microsoft\Microsoft SQL Server'
$r.setup_lines=@((Select-String -LiteralPath "$sql\160\Setup Bootstrap\Log\20261206_173322\Summary_DESKTOP-5KFJFVE_20261206_173322.txt" -Pattern '^\s*(Feature:|Status:|Exit code \(Decimal\):)').Line | ForEach-Object {$_.Trim()})
$r.setup=(Get-ItemProperty "$reg\MSSQL16.MSSQLSERVER\Setup" | Select-Object Edition,Version,PatchLevel)
$r.analysis_setup=(Get-ItemProperty "$reg\MSAS16.MSSQLSERVER\Setup" | Select-Object Edition,Version,PatchLevel)
$r.analysis_mode='unreadable or absent'
try { $mode=(Select-Xml -LiteralPath "$as\Config\msmdsrv.ini" -XPath '//*[local-name()="DeploymentMode"]').Node.InnerText; if ($mode -match '^[012]$') {$r.analysis_mode=[int]$mode} } catch {}
$r.services=@(foreach($n in @('MSSQLSERVER','SQLSERVERAGENT','MSSQLServerOLAPService','MsDtsServer160','SSISScaleOutMaster160','SSISScaleOutWorker160','SQLPBENGINE','SQLPBDMS','MSSQLFDLauncher','MSSQLLaunchpad','SQLBrowser','SQLWriter','postgresql-x64-18')){
  $k="HKLM:\SYSTEM\CurrentControlSet\Services\$n"
  $info=Get-ItemProperty -LiteralPath $k -Name Start -ErrorAction SilentlyContinue
  $out= @(& sc.exe query $n 2>&1)
  $code=$LASTEXITCODE
  $state=@($out | Select-String 'STATE\s+:\s+\d' | ForEach-Object {$_.Line.Trim()})
  [ordered]@{name=$n;registered=[bool]$info;startup_code=$info.Start;sc_exit=$code;sc_state=$state}
})
function FileInfo([string]$path) {
 $f=Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
 [ordered]@{path=$path;visible=[bool]$f;version=if ($f) {$f.VersionInfo.FileVersion}}
}
$r.binaries=@(foreach($path in @("$engine\Binn\sqlservr.exe","$engine\Binn\fdlauncher.exe","$engine\Binn\Launchpad.exe","$engine\Binn\DQSInstaller.exe","$as\bin\msmdsrv.exe","$sql\160\DTS\Binn\MsDtsSrvr.exe","$sql\Client SDK\ODBC\170\Tools\Binn\SQLCMD.EXE","$sql\Client SDK\ODBC\170\Tools\Binn\bcp.exe","$env:windir\System32\msodbcsql17.dll","$env:windir\System32\msodbcsql18.dll","C:\Program Files\PostgreSQL\18\lib\libpq.dll","C:\Users\Administrator\anaconda3\python.exe",'C:\Python315\python.exe')){ FileInfo $path })
$r.drivers=@((Get-ItemProperty 'HKLM:\SOFTWARE\ODBC\ODBCINST.INI\ODBC Drivers').PSObject.Properties.Name | Where-Object {$_ -match 'SQL Server|PostgreSQL'})
$r.runtime_files=@(foreach($p in @("$engine\PYTHON_SERVICES\python.exe","$engine\R_SERVICES\bin\R.exe","$sql\MSSQL16.MSSQLSERVER\PYTHON_SERVICES\python.exe","$sql\MSSQL16.MSSQLSERVER\R_SERVICES\bin\R.exe","$engine\ExternalLanguages\java.exe")){ FileInfo $p })
$r.external_language_top_level_count=@(Get-ChildItem -LiteralPath "$engine\ExternalLanguages" -ErrorAction SilentlyContinue).Count
$r.commands=@(foreach ($n in @('python','conda','rustc','cargo','cl','dotnet','java','Rscript','sqlcmd','bcp')) { $c=Get-Command $n -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1; [ordered]@{name=$n;path=$c.Source}})
$q="SET NOCOUNT ON; SELECT CAST(SERVERPROPERTY('ProductVersion') AS nvarchar(32)),CAST(SERVERPROPERTY('Edition') AS nvarchar(80)); SELECT name,value_in_use FROM sys.configurations WHERE name = 'external scripts enabled'; SELECT FULLTEXTSERVICEPROPERTY('IsFullTextInstalled');"
$lines=@(& sqlcmd -S 'lpc:.' -E -C -l 4 -t 4 -b -W -Q $q 2>&1)
$exit=$LASTEXITCODE
$r.shared_memory=[ordered]@{query=$q;exit=$exit;category=if ($exit -eq 0){'metadata returned'} elseif (($lines -join ' ') -match 'Access is denied|error.*5\b|Zugriff verweigert'){ 'local access denied' } else {'connection failed'};metadata=if ($exit -eq 0){@($lines | ForEach-Object {$_.ToString()})} }
function Sample { @(Get-Process | Where-Object {$_.ProcessName -match '^(sqlservr|sqlagent|msmdsrv|msdtssrvr|launchpad|postgres|sqlservr-polybase|mppexec|dms|dtexec|fdlauncher|sqlbrowser|sqlwriter|sqlceip|codex.*|pwsh|python|msbuild|vmmem.*|ssisscaleout.*)$'} | ForEach-Object {[PSCustomObject]@{pid=$_.Id;name=$_.ProcessName;cpu=$_.CPU;ws=$_.WorkingSet64;private=$_.PrivateMemorySize64}}) }
$a=Sample
$t=[Diagnostics.Stopwatch]::StartNew()
Start-Sleep -Seconds 2
$b=Sample
$t.Stop()
$r.sample=[ordered]@{elapsed_seconds=$t.Elapsed.TotalSeconds;groups=@(foreach($g in ($b | Group-Object name)){ $matched=0;$delta=0.0;foreach($p in $g.Group){$old=$a | Where-Object {$_.pid -eq $p.pid -and $_.name -eq $p.name}; if($null -ne $old.cpu -and $null -ne $p.cpu){$matched++;$delta+=$p.cpu-$old.cpu}};[ordered]@{name=$g.Name;visible=$g.Count;cpu_matched=$matched;cpu_seconds=$delta;ws_end_bytes=($g.Group.ws|Measure-Object -Sum).Sum;private_end_bytes=($g.Group.private|Measure-Object -Sum).Sum}})}
$r | ConvertTo-Json -Depth 7
exit 0
