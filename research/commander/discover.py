"""Read local service metadata, the documented mission catalog and scoped binary manifests."""
from pathlib import Path
import json,re,subprocess,sys,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,ROOT,LOCAL,SCRATCH,check,directory,sha,utc
from children import run
from review import COPILOT
def observe():
    import pyodbc,psutil
    w=directory(SCRATCH/("discovery-"+uuid.uuid4().hex))
    sql={"historical_target":"localhost / LocalAI / localai","authentication":"Windows integrated; LPC only"}
    connection="DRIVER={ODBC Driver 18 for SQL Server};SERVER=lpc:localhost;DATABASE=master;Trusted_Connection=Yes;Encrypt=Yes;TrustServerCertificate=Yes;"
    try:
        cx=pyodbc.connect(connection,timeout=4,autocommit=True)
        try:
            cx.timeout=4
            row=cx.execute("SELECT DB_ID(N'LocalAI'),HAS_PERMS_BY_NAME(NULL,NULL,'VIEW ANY DATABASE')").fetchone()
            sql["catalog_visibility"]=bool(row[1]);sql["database_visible"]=row[0] is not None
            if row[0] is not None:
                files=cx.execute("SELECT physical_name FROM sys.master_files WHERE database_id=DB_ID(N'LocalAI')").fetchall()
                if not files or not all(check(Path(x[0])).drive.upper()=="C:" for x in files):
                    raise ValueError("unverified database storage")
                names={n for r in json.loads((HERE/"RECOVERY.json").read_bytes())["sources"].values() for n in r["referenced_identifiers"]}
                sql["recovered_table_names_present"]=[r[0] for r in cx.execute("SELECT t.name FROM [LocalAI].sys.tables t JOIN [LocalAI].sys.schemas s ON s.schema_id=t.schema_id WHERE s.name=N'localai'") if r[0] in names]
            sql["status"]="catalog_checked"
        finally:cx.close()
    except Exception as e:sql.update(status="catalog_unavailable",error_type=type(e).__name__)
    services=[]
    for s in psutil.win_service_iter():
        try:
            info=s.as_dict()
            if "localai" in info["name"].lower() or "c:\\localai\\" in info["binpath"].lower():
                services.append({"name":info["name"],"state":info["status"]})
        except (psutil.Error,OSError):pass
    codex_bins=list(check(Path(r"C:\Users\Administrator\AppData\Local\OpenAI\Codex\bin")).glob("*/codex.exe"))
    binary={}
    for name,p in (("codex",codex_bins[0] if len(codex_bins)==1 else None),("copilot",COPILOT)):
        if not p:binary[name]={"status":"ambiguous_binary"};continue
        m,o,e=run([p,"--version"],w,20)
        version=re.search(r"\d+\.\d+\.\d+[\w.-]*",o)
        binary[name]=dict(path=str(p),version=version[0].rstrip(".") if version else None,sha256=sha(p),exit=m["exit"])
    return dict(observed_utc=utc(),sql_server=sql,postgresql="Prior sealed mathematical adapter evidence; historical LocalAI source specifically names SQL Server.",localai_windows_services=services,
                service_scope="Visible service registrations with matching name or executable path.",cli=binary,live_memory="No private rows accessed.")
