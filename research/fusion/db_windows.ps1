[CmdletBinding()]
param([ValidateSet('services','adonet','oledb18','oledb19','analysis','ssis','catalog')][string]$Action)
$ErrorActionPreference='Stop'
$base='C:\Program Files\Microsoft SQL Server'
# Fixed shared-memory queries. No input SQL or supplied credentials.
$q='SELECT COUNT(*), AVG((p-y)*(p-y)), (SUM(p*y)-SUM(p)*SUM(y)/COUNT(*))/(SUM(p*p)-SUM(p)*SUM(p)/COUNT(*)) FROM (SELECT CAST(px AS float) p,CAST(yx AS float)y FROM (VALUES(0.1,0),(0.2,0),(0.3,1),(0.4,0),(0.6,1),(0.7,1),(0.8,0),(0.9,1)) f(px,yx)) obs'
$res=[ordered]@{adapter=$Action}
try {
    switch($Action) {
        'services' {
            $names=@('MSSQLSERVER','SQLSERVERAGENT','MSSQLServerOLAPService','MsDtsServer160','SSISScaleOutMaster160','SSISScaleOutWorker160','SQLPBENGINE','SQLPBDMS','MSSQLFDLauncher','MSSQLLaunchpad','SQLBrowser','SQLWriter','postgresql-x64-18')
            $res.services=@(foreach($name in $names){$s=Get-Service -Name $name -ErrorAction SilentlyContinue;[ordered]@{name=$name;state=[string]$s.Status;startup=[string]$s.StartType}})
            $res.odbc=@(Get-OdbcDriver -Platform '64-bit' | Where-Object Name -Match 'SQL Server|PostgreSQL' | ForEach-Object {$k=Get-ItemProperty -LiteralPath ("HKLM:\SOFTWARE\ODBC\ODBCINST.INI\"+$_.Name);$f=Get-Item -LiteralPath $k.Driver -ErrorAction SilentlyContinue;[ordered]@{name=$_.Name;driver=$k.Driver;version=$f.VersionInfo.FileVersion}})
            $res.odbc32=@(Get-OdbcDriver -Platform '32-bit' | Where-Object Name -Match 'SQL Server|PostgreSQL' | Select-Object -ExpandProperty Name)
            $res.oledb=@(foreach($n in @('MSOLEDBSQL','MSOLEDBSQL19','MSOLAP','SQLOLEDB')){[ordered]@{provider=$n;registered=Test-Path -LiteralPath ("HKLM:\SOFTWARE\Classes\"+$n)}})
            $res.processes=@(Get-Process sqlservr,msmdsrv,postgres -ErrorAction SilentlyContinue | Group-Object ProcessName | ForEach-Object {$a=$_.Group | Sort-Object StartTime | Select-Object -First 1;[ordered]@{name=$_.Name;count=$_.Count;oldest_start_utc=$a.StartTime.ToUniversalTime().ToString('o')}})
        }
        'analysis' {
            $cx=New-Object System.Data.OleDb.OleDbConnection 'Provider=MSOLAP;Data Source=localhost;Integrated Security=SSPI;Connect Timeout=4;'
            try {$cx.Open();$cmd=$cx.CreateCommand();$cmd.CommandTimeout=4;$cmd.CommandText='SELECT [Value] FROM $SYSTEM.DISCOVER_PROPERTIES WHERE [PropertyName] = ''DBMSVersion''';$ver=[string]$cmd.ExecuteScalar();if($ver -notmatch '^[\d.]+$'){throw 'unexpected version'};$res.engine_version=$ver}finally{$cx.Dispose()}
        }
        'ssis' {
            $dll=(Get-ChildItem 'C:\Windows\Microsoft.NET\assembly\GAC_MSIL\Microsoft.SqlServer.ManagedDTS\v4.0_16.0.0.0__89845dcd8080cc91' -Filter Microsoft.SqlServer.ManagedDTS.dll).FullName
            Add-Type -Path $dll
            $pkg=New-Object Microsoft.SqlServer.Dts.Runtime.Package
            try {
                $pkg.ProtectionLevel='DontSaveSensitive'
                $variable=$pkg.Variables.Add('SyntheticBrier',$false,'User',[double]0)
                $variable.Expression='((DT_R8)1) / 5';$variable.EvaluateAsExpression=$true
                $res.expression=[double]$variable.Value
                $res.execution=[string]$pkg.Execute()
                if($res.execution -ne 'Success' -or [math]::Abs($res.expression-0.2) -gt 1e-10){throw 'package mismatch'}
            }finally{$pkg.Dispose()}
        }
        default {
            if ($Action -like 'oledb*') {
                $prov=if($Action -eq 'oledb19'){'MSOLEDBSQL19'}else{'MSOLEDBSQL'}
                $cx=New-Object System.Data.OleDb.OleDbConnection ("Provider="+$prov+";Data Source=lpc:localhost;Initial Catalog=master;Integrated Security=SSPI;Trust Server Certificate=True;Connect Timeout=4;")
            } else {
                $cx=New-Object System.Data.SqlClient.SqlConnection 'Data Source=lpc:localhost;Initial Catalog=master;Integrated Security=SSPI;Pooling=false;Connect Timeout=4;Application Name=DHR_Scientific_ReadOnly;'
            }
            try {
                $cx.Open();$cmd=$cx.CreateCommand();$cmd.CommandTimeout=4
                if($Action -eq 'catalog') {
                    $cmd.CommandText="SELECT CONVERT(varchar(32),SERVERPROPERTY('ProductVersion')),CONVERT(varchar(80),SERVERPROPERTY('Edition')),CONVERT(varchar(32),CONNECTIONPROPERTY('net_transport')),CONVERT(varchar(32),CONNECTIONPROPERTY('auth_scheme')),(SELECT CONVERT(int,value_in_use) FROM sys.configurations WHERE name='external scripts enabled'),(SELECT CONVERT(int,value_in_use) FROM sys.configurations WHERE name='polybase enabled'),CONVERT(int,SERVERPROPERTY('IsPolyBaseInstalled')),FULLTEXTSERVICEPROPERTY('IsFullTextInstalled'),(SELECT COUNT(*) FROM sys.external_languages),(SELECT CONVERT(int,is_disabled) FROM sys.server_principals WHERE sid=0x01),IS_SRVROLEMEMBER('sysadmin')"
                    $r=$cmd.ExecuteReader();[void]$r.Read()
                    $fields=@('version','edition','transport','authentication','external_scripts_enabled','polybase_enabled','polybase_installed','fulltext_installed','external_language_rows','builtin_admin_disabled','current_is_sysadmin')
                    for($i=0;$i -lt $fields.Count;$i++){$res[$fields[$i]]=$r.GetValue($i)};$r.Close()
                }else{
                    $cmd.CommandText=$q;$r=$cmd.ExecuteReader();[void]$r.Read()
                    $res.n=[int]$r[0];$res.brier=[double]$r[1];$res.ols_slope=[double]$r[2];$r.Close()
                    if($res.n -ne 8 -or [math]::Abs($res.brier-.2) -gt 1e-9 -or [math]::Abs($res.ols_slope-5/6) -gt 1e-9){throw 'numeric mismatch'}
                }
            }finally{$cx.Dispose()}
        }
    }
    $res.status='verified'
}catch{
    $res.status='probe_failed';$inner=$_.Exception.GetBaseException();$res.exception=$inner.GetType().Name;$res.hresult=$inner.HResult
}
$res | ConvertTo-Json -Compress -Depth 6
if($res.status -ne 'verified'){exit 1}
