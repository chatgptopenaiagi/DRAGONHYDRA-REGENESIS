$ErrorActionPreference='Stop'
$root='C:\Program Files\Microsoft SQL Server'
# Only locally installed component and version metadata. No DSNs, passwords or service command lines.
function Component($name,$path){
    $f=Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
    [ordered]@{name=$name;path=$path;exists=[bool]$f;version=if($f){$f.VersionInfo.ProductVersion}}
}
$p=@(
    Component 'pgAdmin' 'C:\Program Files\PostgreSQL\18\pgAdmin 4\runtime\pgAdmin4.exe'
    Component 'SSMS' 'C:\Program Files\Microsoft SQL Server Management Studio 22\Release\Common7\IDE\SSMS.exe'
    Component 'DQS installer' "$root\MSSQL16.MSSQLSERVER\MSSQL\Binn\DQSInstaller.exe"
    Component 'libpq' 'C:\Program Files\PostgreSQL\18\bin\libpq.dll'
    Component 'libpq C++ header' 'C:\Program Files\PostgreSQL\18\include\libpq-fe.h'
    Component 'libpq import library' 'C:\Program Files\PostgreSQL\18\lib\libpq.lib'
    Component 'bcp' "$root\Client SDK\ODBC\170\Tools\Binn\bcp.exe"
    Component 'SQLCMD' "$root\Client SDK\ODBC\170\Tools\Binn\SQLCMD.EXE"
)
$ole=@(([System.Data.OleDb.OleDbEnumerator]::new().GetElements()).Rows | ForEach-Object {$_.SOURCES_NAME} | Sort-Object -Unique)
$odbc=@(Get-OdbcDriver | Select-Object Name,Platform)
$oct='C:\Users\Administrator\AppData\Local\Programs\GNU Octave\Octave-11.3.0\mingw64\share\octave\packages'
$pkg=@(Get-ChildItem -LiteralPath $oct -Directory | Select-Object -ExpandProperty Name)
$mode=(Select-String -LiteralPath "$root\MSAS16.MSSQLSERVER\OLAP\Config\msmdsrv.ini" -Pattern '^\s*<DeploymentMode>([0-9]+)</DeploymentMode>').Matches.Groups[1].Value
$runtime=@([System.Data.Common.DbProviderFactories]::GetFactoryClasses() | ForEach-Object {$_.InvariantName})
function Sample {
    @(Get-Process sqlservr,postgres,msmdsrv,sqlservr,python,blender -ErrorAction SilentlyContinue | Sort-Object Id -Unique | ForEach-Object {
        [pscustomobject]@{id=$_.Id;name=$_.ProcessName;cpu=$_.CPU;working=$_.WorkingSet64;private=$_.PrivateMemorySize64}
    })
}
$first=Sample
$t=[Diagnostics.Stopwatch]::StartNew()
Start-Sleep -Milliseconds 500
$last=Sample
$t.Stop()
$sample=@(foreach($g in ($last|Group-Object name)){
    $matched=@(foreach($proc in $g.Group){$old=$first | Where-Object id -eq $proc.id;if($old){$proc.cpu-$old.cpu}})
    [ordered]@{name=$g.Name;visible=$g.Count;working_set_sum=[long](($g.Group|Measure-Object working -Sum).Sum);private_sum=[long](($g.Group|Measure-Object private -Sum).Sum);matched=$matched.Count;cpu_delta_s=($matched|Measure-Object -Sum).Sum}
})
[ordered]@{observed_utc=[datetime]::UtcNow.ToString('o');powershell=$PSVersionTable.PSVersion.ToString();files=$p;oledb64=$ole;odbc=$odbc;provider_factories=$runtime;ssas_deployment_mode=$mode;octave_installed_package_directories=$pkg;process_sample_seconds=$t.Elapsed.TotalSeconds;visible_process_groups=$sample} | ConvertTo-Json -Depth 6
