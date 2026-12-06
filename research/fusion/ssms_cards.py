from pathlib import Path
from catalog import CAT,IDE,item
BASE="https://learn.microsoft.com/en-us/"
SQLCARDS={
 "sqltools":("Microsoft SQL Tools MCP","Disconnected stdio tool discovery","ssms/github-copilot/agent-mode","sqltools"),
 "copilot":("GitHub Copilot Agent Mode","Optional SSMS AI assistance","ssms/github-copilot/agent-mode","copilot"),
 "byom":("Bring Your Own Model","Optional model selection in SSMS","ssms/github-copilot/ai-models","copilot"),
 "msclient":("Microsoft.Data.SqlClient","Integrated-authentication numerical SELECT","sql/connect/ado-net/introducing-microsoft-data-sqlclient","msclient"),
 "smo":("SQL Server Management Objects","Read-only engine version via SMO","sql/relational-databases/server-management-objects-smo/overview-smo","smo"),
 "devops":("Database DevOps","Optional Git workflow and schema review","ssms/components-features","devops"),
 "schema":("Schema Compare","Human review of schema differences","ssms/components-features","schema"),
 "dacfx":("Data-tier Application Framework","Compare synthetic schema assumptions in memory","sql/tools/sqlpackage/sqlpackage","dacfx"),
 "querystore":("Query Store","Read-only enablement counts","sql/relational-databases/performance/monitoring-performance-by-using-the-query-store","ssms"),
 "xe":("Extended Events","Count active sessions and event definitions","sql/relational-databases/extended-events/extended-events","xe"),
 "activity":("Activity Monitor","SSMS performance UI and request-count metadata","ssms/activity-monitor/activity-monitor","ssms"),
 "dta":("Database Engine Tuning Advisor","Installed workload tuning utility","sql/relational-databases/performance/database-engine-tuning-advisor","dta")}
def extend(registry,ssms,vendor):
    for k,(title,cap,docs,fid) in SQLCARDS.items():
        f=ssms["files"][fid];status="installed" if f["exists"] else "unavailable"
        if k in ("msclient","smo") and ssms["functional"].get(k):status="verified"
        if k=="dacfx" and ssms.get("dacfx",{}).get("verified"):status="verified"
        if k=="sqltools":status=vendor["status"]
        if k in ("xe","querystore"):status="metadata_verified"
        if k=="byom":status="documented_preview"
        limits={"sqltools":"16-tool catalog was observed outside SSMS. No vendor tool invoked. No Codex configuration or independent database authentication.",
           "byom":"Account entitlement, provider credentials and model operation untested.","copilot":"Installed components. Account entitlement and agent session untested.",
           "devops":"Git integration files present. Repository orchestration untested.","schema":"SSMS extension present. DacFx has a separate synthetic test.",
           "activity":"Request DMV access confirmed. GUI operation untested.","dta":"Binary discovered. No workload tuning or index changes."}
        rec=item(title,f["path"],f["version"] or ssms["display_version"],cap,"SSMS / local",BASE+docs)
        rec.update(status=status,installed_file=f["exists"],home="https://learn.microsoft.com/en-us/ssms/",last_verified_utc=ssms["observed_utc"],limitation=limits.get(k,"Fixed local verification only."),artifacts=["observed/microsoft-mcp.json" if k=="sqltools" else "observed/ssms.json"])
        registry[k]=rec
    registry["ssms"]["version"]=ssms["display_version"]+" (build "+ssms["installation_build"]+")"
