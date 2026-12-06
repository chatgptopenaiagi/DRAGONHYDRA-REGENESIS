import sys,subprocess,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from backend import view,HIST_HASH
from collections import defaultdict
from csv import DictReader
def ascii_json(v):
    return json.dumps(v,ensure_ascii=True,sort_keys=True,allow_nan=False,separators=(",",":"))
def dbcall(engine,op,**kwargs):
    sys.path.insert(0,str(ROOT/"research/fusion"))
    from vault import LocalVault,wipe
    login=LocalVault().read("postgresql") if engine=="pg" else None
    if engine=="pg" and not login:raise RuntimeError("PostgreSQL18 Credential Manager entry required")
    try:
        payload=dict(engine=engine,op=op,**kwargs)
        if login:payload["login"]=[login[0],login[1].decode("utf-16-le")]
        env={k:os.environ[k] for k in ("SystemRoot","WINDIR","COMPUTERNAME") if k in os.environ}
        scratch=mkdir(STATE/"php-temp")
        env.update(PATH=r"C:\xampp\php;C:\Windows\System32",TEMP=str(scratch),TMP=str(scratch),PGREQUIREAUTH="scram-sha-256",PGGSSENCMODE="disable",PGPASSFILE=str(scratch/"absent"),PGCLIENTENCODING="UTF8",PGCONNECT_TIMEOUT="4")
        if Path(env["PGPASSFILE"]).exists():raise ValueError("Unexpected passfile")
        cp=subprocess.run([r"C:\xampp\php\php.exe","-n","-d",r"extension_dir=C:\xampp\php\ext","-d","extension=pdo_pgsql","-d","extension=pdo_odbc",str(HERE/"dbcli.php")],
           input=ascii_json(payload).encode(),capture_output=True,env=env,cwd=HERE,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
        try:r=json.loads(cp.stdout)
        except ValueError:raise RuntimeError(engine+" PHP/driver unavailable") from None
        if cp.returncode:raise RuntimeError(engine+" "+str(r.get("stage"))+" "+str(r.get("error"))+" "+str(r.get("code")))
        return r
    finally:
        if login:wipe(login[1])
def rows_for(v):
    tables=defaultdict(list)
    def add(table,id,**cols):
        item=dict(id=id,**cols);item["row_hash"]=digest(canonical(item));tables[table].append(item)
    for f in v["rows"]:
        fid=f["fixture"];h=f["receipt"];cfg=f["configuration_sha256"];c=dict(acquired_utc=f["source_acquired_utc"],cutoff_utc=f["cutoff_utc"])
        add("fixtures",fid,league=f["league"],home_team=f["names"][0],away_team=f["names"][1],kickoff_utc=f["scheduled_utc"],parent_hash=h,**c)
        import io
        csv_rows={r["model"]:r for r in DictReader(io.StringIO(f["comparison_csv"]))}
        if set(csv_rows)!=set(f["models"]):raise ValueError("CSV model coverage differs")
        for model,m in f["models"].items():
            rid=m["forecast_id"];diag=m.get("diagnostic") or {};p={k:float(csv_rows[model][k]) for k in LABELS}
            if p!=m["p"] or csv_rows[model]["receipt"]!=h or csv_rows[model]["cutoff_utc"]!=c["cutoff_utc"]:raise ValueError("CSV receipt differs")
            add("model_runs",rid,model=model,config_hash=cfg,dataset_hash=f["dataset_sha256"],implementation_hash=f["implementation_sha256"],seed_text=str(f["mc_seed"]) if model=="monte_carlo" else "",draws=v["config"]["mc_draws"] if model=="monte_carlo" else 0,**c)
            add("sealed_forecasts",rid,fixture_id=fid,run_id=rid,model=model,home_p=p["Home"],draw_p=p["Draw"],away_p=p["Away"],entropy_bits=m["entropy_bits"],decision=m["decision"],receipt_hash=h,config_hash=cfg,**c)
            for i,row in enumerate(diag.get("grid",[])):
                for j,val in enumerate(row):add("scoreline_grids",f"{rid}/{i}/{j}",forecast_id=rid,home_goals=i,away_goals=j,probability=val,supplement_hash=f["supplement"]["sha256"],**c)
            if diag:add("verification_receipts",rid+"/replay",fixture_id=fid,engine=diag["engine"],checked_utc=f["supplement"]["diagnostic_utc"],receipt_hash=h,config_hash=cfg,detail=ascii_json(diag.get("diff",{})),**c)
            for item,value in (("entropy",m["entropy_bits"]),("outcome vector",p),("scoreline modes",diag.get("top")),("rates",diag.get("rates")),("tau",diag.get("tau"))):
                if value is not None:add("cognitive_instrument_results",rid+"/"+item,fixture_id=fid,model=model,instrument=item,status="sealed" if item in ("entropy","outcome vector") else "supplement",detail=ascii_json(value),receipt_hash=h,**c)
        add("cognitive_instrument_results",h+"/gate",fixture_id=fid,model="ensemble",instrument="gate trace",status="verified",detail=ascii_json(f["gate"]),receipt_hash=h,**c)
        for reason in f["alerts"]:add("contradiction_log",digest(canonical([h,reason,v["as_of"]])),fixture_id=fid,observed_utc=v["as_of"],reason=reason,receipt_hash=h,**c)
    hist=json.loads((ROOT/"research/bundesliga/v1/observatory.json").read_bytes())
    for f in hist["forecasts"]:
        if f.get("ft"):add("historical_matches",f["id"],league="bl1",home_team=f["home"],away_team=f["away"],home_goals=f["ft"][0],away_goals=f["ft"][1],source_hash=HIST_HASH,acquired_utc=hist["experiment"]["actual_capture"],cutoff_utc=f["cutoff"]+"T00:00:00Z",clock_kind="retrospective calendar date UTC convention")
    for league,c in v["metrics"].items():
        for pop,key in (("full","full"),("retained","retained_metrics")):
            for model,m in c[key].items():add("cohort_metrics","/".join([v["ledger"]["head"],league,pop,model]),league=league,model=model,population=pop,sample_n=m["n"],detail=ascii_json(m),receipt_hash=v["ledger"]["head"])
    s=ascii_json(v);hh=digest(s.encode());parts=[s[i:i+2048] for i in range(0,len(s),2048)]
    for i,ch in enumerate(parts):add("publication_chunks",hh+f"/{i:06d}",publication=hh,ordinal=i,chunk_data=ch)
    add("publications",hh,head_hash=v["ledger"]["head"],payload_hash=hh,total_chunks=len(parts),as_of_utc=v["as_of"])
    return tables,hh
def capture_view():
    v=view(frozen_clock=True)
    from backend import csv_for
    for f in v["rows"]:
        f["audit"]=None
        f["seed_exact"]=str(f["mc_seed"])
        f["comparison_csv"]=csv_for(f,f,f["supplement"],f["receipt"])
    return v
def sync(confirmed=False):
    if not confirmed:raise ValueError("Operator confirmation required")
    import sqlite3
    with closing(sqlite3.connect(check(mkdir(STATE)/'publish-lock.sqlite3',ROOT),timeout=8)) as guard:
        guard.execute('BEGIN IMMEDIATE')
        return publish_snapshot()

def publish_snapshot():
    v=capture_view();tables,hh=rows_for(v);results={}
    for e in ("pg","ms"):
        p=dbcall(e,"probe")
        for raw in [p["path"],*p["extra"]]:check(Path(raw))
        if not p["exists"]:dbcall(e,"create",confirm="create dedicated database")
        results[e]=dbcall(e,"import",confirm="append checked rows",tables=tables)
    rec=dict(publication=hh,head=v["ledger"]["head"],rows=len(v["rows"]),models=v["ledger"]["model_records"],committed=results,verified_utc=stamp(clock()))
    save(STATE/"active-publication.json",canonical(rec));return rec
if __name__=="__main__":
    if sys.argv[1]=="probe":print(ascii_json({e:dbcall(e,"probe") for e in ("pg","ms")}))
    elif sys.argv[1]=="sync" and sys.argv[2:]==["--operator-confirmed"]:print(ascii_json(sync(True)))
