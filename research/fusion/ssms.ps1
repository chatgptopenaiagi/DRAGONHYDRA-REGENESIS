$ErrorActionPreference='Stop'
$root='C:\Program Files\Microsoft SQL Server Management Studio 22\Release'
$ide=Join-Path $root 'Common7\IDE'
$m=Join-Path $ide 'Extensions\Microsoft\SSMS.CopilotUiTools\McpServer'
$v=& 'C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe' -all -prerelease -products '*' -format json | ConvertFrom-Json | Where-Object installationPath -eq $root
$files=[ordered]@{}
foreach($pair in @(
    @('ssms',"$ide\SSMS.exe"),@('sqltools',"$m\SQLtoolsMCPserver.exe"),@('copilot',"$ide\CopilotCli\copilot.exe"),
    @('smo',"$ide\Microsoft.SqlServer.Smo.dll"),@('msclient',"$ide\Microsoft.Data.SqlClient.dll"),
    @('devops',"$ide\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Microsoft.TeamFoundation.Git.HostingProvider.AzureDevOps.dll"),
    @('schema',"$ide\Extensions\Microsoft\SSMS.SchemaCompare\Microsoft.SqlServer.Management.SchemaCompare.dll"),
    @('dacfx',"$ide\Extensions\Application\Microsoft.SqlServer.Dac.dll"),@('xe',"$ide\Microsoft.SqlServer.Management.XEvent.dll"),
    @('dta',"$root\Common7\DTA.EXE"),@('eula',"$root\Licenses\CoPilot for SQL SERVER MANAGEMENT STUDIO - EULA.rtf")
)){
    $f=Get-Item -LiteralPath $pair[1] -ErrorAction SilentlyContinue
    $files[$pair[0]]=[ordered]@{path=$pair[1];exists=[bool]$f;version=if($f){$f.VersionInfo.ProductVersion}}
}
$cfg=Get-Content "$m\appsettings.json" -Raw|ConvertFrom-Json
$manifest=(Get-Content "$m\mcp.json" -Raw|ConvertFrom-Json).servers.'sql-tools'
$cx=[System.Data.SqlClient.SqlConnection]::new('Server=lpc:localhost;Database=master;Integrated Security=true;Connect Timeout=4;Pooling=false;Application Name=DHR metadata;')
$observed=[ordered]@{}
try{
  $cx.Open();$cmd=$cx.CreateCommand();$cmd.CommandTimeout=4
  $queries=[ordered]@{
   query_store_master="SELECT is_query_store_on FROM sys.databases WHERE database_id=DB_ID()";
   visible_user_databases="SELECT COUNT(*) FROM sys.databases WHERE database_id>4";
   visible_user_query_stores_on="SELECT COUNT(*) FROM sys.databases WHERE database_id>4 AND is_query_store_on=1";
   active_xe_sessions="SELECT COUNT(*) FROM sys.dm_xe_sessions";
   registered_xe_events="SELECT COUNT(*) FROM sys.dm_xe_objects WHERE object_type='event'";
   visible_requests="SELECT COUNT(*) FROM sys.dm_exec_requests";
   semantic_database="SELECT COUNT(*) FROM sys.fulltext_semantic_language_statistics_database";
   dqs_main_registered="SELECT COUNT(*) FROM sys.databases WHERE name='DQS_MAIN'";
  }
  foreach($q in $queries.GetEnumerator()){try{$cmd.CommandText=$q.Value;$observed[$q.Key]=[int]$cmd.ExecuteScalar()}catch{$observed[$q.Key]='unavailable'}}
}finally{$cx.Dispose()}
[ordered]@{observed_utc=[datetime]::UtcNow.ToString('o');display_version=$v.catalog.productDisplayVersion;installation_build=$v.installationVersion;files=$files;metadata=$observed;transport=$cfg.McpServerConfig.TransportType;packaged_connection_provider=$cfg.SqlTools.ConnectionProvider;ssms_manifest_provider=$manifest.env.SQLtools__ConnectionProvider;ssms_skill_provider=$manifest.env.SQLtools__SkillContentProvider;manifest_arg_count=@($manifest.args).Count;executable_sha256=(Get-FileHash "$m\SQLtoolsMCPserver.exe").Hash.ToLowerInvariant()}|ConvertTo-Json -Depth 6
