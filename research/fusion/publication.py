from pathlib import Path
import csv,importlib,io,json,math,os,sqlite3,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from storage import HERE,write,save,utc
from catalog import CAT
def load_file(p):return json.loads(Path(p).read_bytes())
def csv_bytes(fields,rows):
    s=io.StringIO();w=csv.writer(s,lineterminator="\n");w.writerow(fields);w.writerows(rows);return s.getvalue().encode()
def publish(dest,registry):
    db=load_file(dest/"database.json")["probes"];science=load_file(dest/"science.json")["engines"]
    host=load_file(dest/"host.json");inventory={}
    for key,spec in CAT.items():
        exe=spec["exe"];installed=bool(exe and Path(exe).is_file());row=dict(spec,installed_file=installed)
        row["home"]=spec["docs"].split("/")[0]+"//"+spec["docs"].split("/")[2]+"/"
        row["status"]="installed" if installed else "unavailable"
        rec=science.get(key) or db.get({"odbc":"ODBC Driver 18 for SQL Server","oledb":"oledb19"}.get(key,key))
        if rec:
            res=rec.get("result",rec);row.update(status=res["status"],last_verified_utc=rec["observed_utc"],resources=rec.get("resources"),max_abs_error=res.get("max_abs_error"))
            row["artifacts"]=["observed/science.json" if key in science else "observed/database.json"]
            if "artifact" in res:row["artifacts"].append("observed/"+res["artifact"])
        if key in ("polybase","ml"):
            field="polybase_enabled" if key=="polybase" else "external_scripts_enabled"
            row.update(status="policy_disabled" if not db["catalog"]["result"][field] else "configured",last_verified_utc=db["catalog"]["observed_utc"])
        if key=="anaconda":row.update(status="verified",version=host["python"],last_verified_utc=host["observed_utc"],artifacts=["observed/host.json"])
        if key=="sqlite":row["version"]=db_version()
        if key in ("sympy","scipy","mcp"):row["version"]=host["packages"][key]
        for f in host["files"]:
            if key in ("pgadmin","ssms","sqlcmd") and f["name"].lower()==key:
                row["version"]=(f["version"] or "").strip('"')
        if key=="labplot":row.update(status="partial",limitation="CSV interchange available. Installed CLI returned exit 1 without a verified PNG.",artifacts=["observed/risk.csv","observed/labplot-window.json"])
        if key=="godot":row["limitation"]="Headless score controls and a separate interactive slider scene. No Android export."
        if key=="cuda":row["limitation"]="Eight threads; host reduces GPU terms. No throughput advantage established."
        if key=="cpp":row["limitation"]="ODBC 18 and Windows integrated SQL Server verified. PostgreSQL headers and library inventoried."
        if key=="odbc":row["limitation"]="Detailed 32/64-bit modern and legacy results in driver-matrix.json. psqlODBC uses process-local libpq 18."
        if key in ("rust","jamovi","duckdb","scilab"):row["limitation"]="Missing in scoped search or supported runtime. No installation performed."
        if key in ("postgresql","sqlserver"):row["limitation"]="Routine role guard requires a suitable dedicated identity. Elevated diagnostic used fixed read-only operations."
        inventory[key]=row
    if (dest/"ssms.json").exists() and (dest/"microsoft-mcp.json").exists():
        from ssms_cards import extend
        extend(inventory,load_file(dest/"ssms.json"),load_file(dest/"microsoft-mcp.json"))
    write(registry,dict(schema=1,observed_utc=utc(),base_registry="../../CAPABILITY-REGISTRY.json",instruments=inventory,
        database_details="observed/database.json",driver_details="observed/driver-matrix.json",host_details="observed/host.json",provider_inventory="observed/provider-inventory.json"))
    comparisons=[(k,m,format(v,".17g")) for k,r in science.items() for m,v in r.get("values",{}).items() if type(v) in (float,int)]
    for k in ("postgresql","sqlserver"):
        comparisons.extend((k,m,format(v,".17g")) for m,v in db[k]["result"].get("descriptive",{}).get("values",{}).items())
    save(dest/"comparison.csv",csv_bytes(["engine","endpoint","observed"],comparisons))
    plots(dest,science)
def db_version():
    import subprocess
    from catalog import P315
    return subprocess.check_output([P315,"-I","-B","-c","import sqlite3;print(sqlite3.sqlite_version)"],text=True,timeout=5).strip()
def plots(dest,science):
    os.environ["MPLCONFIGDIR"]=str(HERE/".tmp"/"mpl")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.stats import beta,binom
    import numpy as np
    with (dest/"exchange.csv").open() as f:rows=[(float(r["p"]),int(r["y"])) for r in csv.DictReader(f)]
    x=np.arange(5);dist=binom.pmf(x,4,.25)
    save(dest/"distribution.csv",csv_bytes(["successes","probability"],zip(x,dist)))
    bins=[]
    for lo,hi in [(0,.25),(.25,.5),(.5,.75),(.75,1.01)]:
        group=[(p,y) for p,y in rows if lo<=p<hi]
        if group:bins.append((sum(p for p,y in group)/len(group),sum(y for p,y in group)/len(group),len(group)))
    save(dest/"calibration.csv",csv_bytes(["mean_forecast","observed_frequency","n"],bins))
    q=np.linspace(.001,.999,201);density=beta.pdf(q,6,7)
    save(dest/"posterior.csv",csv_bytes(["event_rate","beta_6_7_density"],zip(q,density)))
    fig,ax=plt.subplots(2,2,figsize=(10,6.6),layout="constrained")
    fig.suptitle("Synthetic cross-engine verification",fontsize=17,fontweight="bold")
    a,b,c,d=ax.ravel();a.bar(x,dist,color="#22778b");a.set(title="Binomial probability · 4 trials, p = ¼",xlabel="Successes",ylabel="Probability",xticks=x)
    b.plot([0,1],[0,1],"--",color="0.6");b.scatter([v[0] for v in bins],[v[1] for v in bins],color="#22778b",s=50)
    b.set(title="Calibration · 2 observations per bin",xlabel="Mean forecast",ylabel="Observed frequency",xlim=(0,1),ylim=(-.05,1.05))
    c.plot(q,density,color="#22778b");c.fill_between(q,density,alpha=.12);c.axvline(6/13,ls="--",color="#a94b26");c.set(title="Posterior uncertainty · Beta(6,7)",xlabel="Event rate",ylabel="Density")
    with (dest/"risk.csv").open() as f:risk=list(csv.DictReader(f))
    d.plot([float(v["coverage"]) for v in risk],[float(v["brier"]) for v in risk],"o-",color="#a94b26");d.set(title="Selective risk · confidence ties kept together",xlabel="Fraction retained",ylabel="Mean Brier loss",xlim=(.2,1.05),ylim=(0,.35))
    fig.savefig(dest/"verification.png",dpi=130);plt.close(fig)
if __name__=="__main__":publish(Path(sys.argv[1]),Path(sys.argv[2]))
