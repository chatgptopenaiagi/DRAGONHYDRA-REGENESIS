import json,tempfile
from pathlib import Path
from catalog import ANA,CAT,PS
from storage import HERE
def run(k,dest):
    from lab import ENGINES,run_one
    if k in ENGINES:return run_one(k,dest)
    if k=="sqltools":
        from vendor_probe import run as discover
        r=discover(dest);return {"status":r["status"],"tool_count":len(r.get("tools",{}))}
    if k in ("msclient","smo","xe","querystore","activity","dacfx"):
        from ssms_research import run as inspect
        inspect(dest);info=json.loads((dest/"ssms.json").read_bytes())
        ok=info["functional"].get(k) if k in ("msclient","smo") else (info.get("dacfx",{}).get("verified") if k=="dacfx" else bool(info["metadata"]))
        return {"status":"verified" if ok else "unverified","detail":"Fixed local discovery and synthetic model checks","resources":info["metadata_resources"]}
    if k in ("postgresql","sqlserver","psql","sqlcmd","odbc"):
        name="ODBC Driver 18 for SQL Server" if k=="odbc" else k
        cmd=[ANA,"-I","-B",HERE/"db_worker.py",name]
    elif k=="anaconda":cmd=[ANA,"-I","-B","-c","import json,platform;print(json.dumps(dict(status='verified',version=platform.python_version())))"]
    elif k=="mcp":cmd=[ANA,"-I","-B",HERE/"science_mcp_probe.py"]
    elif k in ("analysis","ssis","adonet","oledb","polybase","ml"):
        cmd=[PS,"-NoProfile","-File",HERE/"db_windows.ps1",{"oledb":"oledb19","ml":"catalog","polybase":"catalog"}.get(k,k)]
    else:raise ValueError("unsupported diagnostic")
    from measure import measured
    m,out,_=measured(cmd,dest,25)
    try:result=json.loads(out)
    except ValueError:result={"status":"diagnostic_failed"}
    return dict(result,status=result.get("status","verified" if not m["exit"] else "failed"),resources=m)
