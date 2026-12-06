"""Explicit interactive-account diagnostic. No persisted state on either database."""
from pathlib import Path
import csv,io,json,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import ANA,PS
from storage import HERE,utc,save,write,sha
from measure import measured
from db_clients import SQL_DRIVERS,PG_DRIVERS
def exchange(receipts):
    wanted=(HERE/"fixture.csv").read_bytes()
    providers=[]
    for system in ("postgresql","sqlserver"):
        item=receipts.get(system,{}).get("result",{}).get("fixture",{})
        if item.get("status")!="verified":continue
        buf=io.StringIO();w=csv.writer(buf,lineterminator="\n");w.writerow(["p","y"])
        for p,y in item["rows"]:
            if y not in (0,1):raise ValueError("invalid outcome")
            w.writerow([p,int(y)])
        if buf.getvalue().encode()!=wanted:raise ValueError("mismatched synthetic exchange")
        providers.append(system)
    return wanted,providers
def cycle(dest):
    dest.mkdir(parents=True,exist_ok=True);tmp=HERE/".tmp";tmp.mkdir(exist_ok=True)
    probes={k:[ANA,"-I","-B",HERE/"db_worker.py",k] for k in ("postgresql","sqlserver","psql","sqlcmd")+SQL_DRIVERS+PG_DRIVERS}
    for k in ("services","catalog","adonet","oledb18","oledb19","analysis","ssis"):
        probes[k]=[PS,"-NoProfile","-File",HERE/"db_windows.ps1",k]
    probes["mcp"]=[ANA,"-I","-B",HERE/"mcp_probe.py"]
    rows={}
    with tempfile.TemporaryDirectory(dir=tmp) as wd:
        for name,cmd in probes.items():
            meta,out,_=measured(cmd,Path(wd),timeout=30)
            try:
                result=json.loads(out)
                if name=="mcp":result["status"]="verified" if all(v["status"]=="verified" for v in result["results"].values()) else "partial"
            except (ValueError,KeyError):result={"status":"timeout" if meta["timed_out"] else "no_structured_output"}
            rows[name]=dict(observed_utc=utc(),result=result,resources=meta)
    data,providers=exchange(rows)
    save(dest/"exchange.csv",data)
    report=dict(schema=1,observed_utc=utc(),probes=rows,exchange=dict(origin=providers or ["offline frozen fixture"],sha256=sha(dest/"exchange.csv")),
        authorization="Explicit fixed local read-only diagnostics under current Windows identity. Routine operations have an additional administrative-role guard.")
    write(dest/"database.json",report)
    return report
if __name__=="__main__":
    report=cycle(Path(sys.argv[1]));print(json.dumps({k:v["result"]["status"] for k,v in report["probes"].items()}))
