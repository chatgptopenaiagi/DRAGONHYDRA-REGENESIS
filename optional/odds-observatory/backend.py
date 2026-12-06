from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from performance import report,stats,scores
from forecast import outcome
from workflow import verify
import asyncio,csv,io,sqlite3,math
QUEUE_DIR = ROOT/"research/commander/state"
HIST_HASH="7abe37769efd2e32c311af84bbf93ac5eb3e280e16590456653b7fd471a652d4"
CSV_FIELDS=["fixture","league","scheduled_utc","forecast_id","model","Home","Draw","Away","entropy_bits","decision","brier","log_loss","receipt","configuration_sha256","cutoff_utc","supplement_sha256"]
def history():
    b=(ROOT/"research/bundesliga/v1/observatory.json").read_bytes()
    if digest(b)!=HIST_HASH:raise ValueError("Historical holdout changed")
    j=json.loads(b);return dict(hash=HIST_HASH,models=j["summary"]["populations"]["all"]["models"],n=j["summary"]["populations"]["all"]["n"],period=j["experiment"]["holdout"])
def gate(f):
    ent=f["models"]["ensemble"]["entropy_bits"]/math.log2(3);tv=f["disagreement"]["tv"]
    if not (0 <= ent <= 1+1e-12 and 0 <= tv <= 1) or f["decision"] not in ("predict","abstain"):
        raise ValueError("Invalid gate evidence")
    blocked=ent>.965 or tv>.12
    if blocked!=(f["decision"]=="abstain"):raise ValueError("Archived gate conflicts with thresholds")
    return {"normalized_entropy":ent,"tv":tv,"js_bits":f["disagreement"]["js_bits"],"entropy_limit":.965,"tv_limit":.12,"entropy_block":ent>.965,"tv_block":tv>.12,"retained":not blocked}
def fixture_view(f,v,now):
    h=f["receipt"];s=load_supp(h);truth=v["outcomes"].get(f["fixture"],{});y=LABELS[outcome(*truth["score"])] if truth.get("status")=="final" else None
    state=truth.get("status","pending")
    phase="Scored" if y else state.title() if state in ("void","unresolved") else "Locked" if instant(f["scheduled_utc"])<=now else "Open"
    m={}
    for k,x in f["models"].items():
        p=x["p"]
        if set(p)!=set(LABELS) or any(not math.isfinite(z) or not 0<z<1 for z in p.values()) or abs(sum(p.values())-1)>TOL:raise ValueError("Invalid forecast vector")
        losses=scores(p,y) if y else (None,None,None)
        m[k]=dict(x,title=TITLES.get(k,k),brier=losses[0],log_loss=losses[1],diagnostic=(s or {}).get("models",{}).get(k))
    return {**f,"models":m,"phase":phase,"truth":truth,"gate":gate(f),"supplement":None if not s else {k:s[k] for k in ("sha256","diagnostic_utc","elo","scope")},"audit":None,
            "alerts":[x["reason"] for x in v["alerts"] if x["fixture"]==f["fixture"]],"revisions":v["revisions"].get(f["fixture"],[])}
def view(frozen_clock=False):
    with ledger() as (db,tip):
        verified=verify(db)
        if frozen_clock:
            times=[events(db)[-1]["at"]]
            for event in events(db,"forecast"):
                s=load_supp(event["hash"])
                if s:times.append(s["diagnostic_utc"])
            now=max(map(instant,times))
        else:
            now=clock()
        v=report(db,now)
        rows=[fixture_view(f,v,now) for f in v["forecasts"]]
    metrics={}
    for league,c in v["cohorts"].items():
        pairs=[(f,LABELS[outcome(*f["truth"]["score"])]) for f in rows if f["league"]==league and f["phase"]=="Scored"]
        metrics[league]=dict(issued=c["issued"],retained=c["gate_predict"],coverage=c["coverage"],scored=c["scored"],full=c["metrics"],
            retained_metrics={k:stats([p for p in pairs if p[0]["gate"]["retained"]],k) for k in protocol()["models"]})
    return dict(as_of=stamp(now),ledger=verified,rows=sorted(rows,key=lambda f:(f["scheduled_utc"],f["fixture"])),metrics=metrics,
                history=history(),config=protocol()["model"],abilities=ABILITIES,tool="verify_fixture")
def queue(h,ability,model):
    if ability not in ABILITIES or model not in TITLES:raise ValueError("Unknown instrument")
    with ledger() as (db,_):f=fixture(db,h)
    folder=mkdir(QUEUE_DIR);p=check(folder/"odds-requests.sqlite3",ROOT)
    with closing(sqlite3.connect(p,timeout=8)) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS requests(receipt TEXT, fixture TEXT, instrument TEXT, model TEXT, created_utc TEXT, status TEXT, PRIMARY KEY(receipt,instrument,model))")
        db.execute("INSERT OR IGNORE INTO requests VALUES(?,?,?,?,?,'pending human review')",(h,f["fixture"],ability,model,stamp(clock())))
        row=db.execute("SELECT created_utc,status FROM requests WHERE receipt=? AND instrument=? AND model=?",(h,ability,model)).fetchone()
    return dict(status=row[1],created=row[0],instrument=ability,fixture=f["fixture"])
def requests():
    p=check(QUEUE_DIR/"odds-requests.sqlite3",ROOT)
    if not p.exists():return []
    with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)) as db:
        return [dict(zip(("fixture","instrument","model","created","status"),r)) for r in db.execute("SELECT fixture,instrument,model,created_utc,status FROM requests ORDER BY created_utc DESC LIMIT 200")]
async def audit(h):
    fixed_hash(h)
    from mcp import ClientSession
    from mcp.client.stdio import stdio_client,StdioServerParameters
    conf=StdioServerParameters(command=sys.executable,args=["-I","-B",str(HERE/"audit_mcp.py")],cwd=str(HERE))
    async with stdio_client(conf) as (rd,wr),ClientSession(rd,wr) as session:
        init=await session.initialize()
        names=[t.name for t in (await session.list_tools()).tools]
        if names!=["verify_fixture"]:raise ValueError("Unexpected MCP tool schema")
        r=await session.call_tool("verify_fixture",{"receipt":h})
        if r.is_error:raise ValueError("Fixture verification failed")
        d=r.structured_content or json.loads(r.content[0].text)
        if d["receipt"]!=h:raise ValueError("MCP returned another fixture")
    d["protocol"]=init.protocol_version;v=dict(data=d,sha256=digest(canonical(d)))
    return v

def checked_csv(text):
    for row in csv.reader(io.StringIO(text,newline=""),strict=True):
        for cell in row:
            if cell.startswith(("\t","\r","\n")) or cell.lstrip().startswith(("=","+","-","@")):
                raise ValueError("Unsafe spreadsheet cell in scientific export")
    return text

def csv_for(f,row,s,h):
    data=io.StringIO(newline="");w=csv.DictWriter(data,fieldnames=CSV_FIELDS,lineterminator="\n");w.writeheader()
    for k in protocol()["models"]:
        x=row["models"][k];w.writerow(dict(fixture=f["fixture"],league=f["league"],scheduled_utc=f["scheduled_utc"],forecast_id=x["forecast_id"],model=k,
            **x["p"],entropy_bits=x["entropy_bits"],decision=x["decision"],brier=x["brier"],log_loss=x["log_loss"],receipt=h,configuration_sha256=f["configuration_sha256"],cutoff_utc=f["cutoff_utc"],supplement_sha256=s["sha256"] if s else ""))
    return checked_csv(data.getvalue())
def main(args):
    a=args[0]
    if a=="view":return view()
    if a=="seal":
        from diagnostics import seal
        return seal()
    if a=="replay":
        with ledger() as (db,_):return verify(db)
    if a=="queue":return queue(*args[1:])
    if a=="requests":return requests()
    raise ValueError("Unregistered operation")
if __name__=="__main__":
    print(json.dumps(main(sys.argv[1:]),allow_nan=False,ensure_ascii=True,separators=(",",":")))
