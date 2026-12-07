from pathlib import Path
import sys,json,asyncio,base64,sqlite3
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from backend import audit,main,checked_csv
from store import dbcall,ascii_json,capture_view,rows_for
def published(expected=None):
    ptr=json.loads(check(STATE/"active-publication.json",ROOT).read_bytes())
    publication=fixed_hash(ptr["publication"])
    if expected is not None and fixed_hash(expected)!=publication:raise ValueError("Publication changed. Reload the fixture first.")
    stored=dbcall("ms","publication",id=publication)
    raw=base64.b64decode(stored["bytes"],validate=True)
    if digest(raw)!=publication or stored["head"]!=ptr["head"]:raise ValueError("SQL publication differs from checkpoint")
    v=json.loads(raw)
    if v["ledger"]["head"]!=ptr["head"]:raise ValueError("Published ledger head differs")
    return publication,v

def selected(v,h):
    h=fixed_hash(h)
    for row in v["rows"]:
        if row["receipt"]==h:return row
    raise ValueError("Fixture absent from displayed publication")

def export_published(h,expected=None):
    pub,v=published(expected);row=selected(v,h)
    with ledger() as (db,_):
        event=next(e for e in events(db,"forecast") if e["hash"]==h)
    csv=checked_csv(row["comparison_csv"]).encode("utf8")
    audit_record=dbcall("ms","latest_audit",receipt=h)
    supplement=load_supp(h) if row["supplement"] else None
    if supplement and supplement["sha256"]!=row["supplement"]["sha256"]:raise ValueError("Supplement differs from publication")
    receipt=dict(schema=1,publication=pub,forecast_event=event,ledger_head=v["ledger"]["head"],supplement=supplement,
                 audit=audit_record,outcome=row["truth"],revisions=row["revisions"],csv_sha256=digest(csv))
    body=canonical(receipt);dst=mkdir(STATE/"exports"/digest(body))
    save(dst/"comparison.csv",csv);save(dst/"receipt.json",body)
    return {"csv":str(dst/"comparison.csv"),"receipt":str(dst/"receipt.json"),"sha256":digest(body)}

def verify_append(h,expected):
    fixed_hash(h)
    with closing(sqlite3.connect(check(mkdir(STATE)/"audit-lock.sqlite3",ROOT),timeout=8)) as guard:
        guard.execute("BEGIN IMMEDIATE")
        return commit_fixture_check(h,expected)

def commit_fixture_check(h,expected):
    _,v=published(expected)
    selected(v,h)
    with ledger() as (db,_):f=fixture(db,h)
    pending=check(STATE/"pending"/(h+".json"),ROOT)
    if pending.exists():a=json.loads(pending.read_bytes())
    else:
        a=asyncio.run(asyncio.wait_for(audit(h),70));save(pending,canonical(a))
    d=a["data"]
    if d["receipt"]!=h or a["sha256"]!=digest(canonical(d)):raise ValueError("Pending audit does not match fixture")
    text=ascii_json(d);id="mcp-"+digest(text.encode());c=dict(acquired_utc=f["source_acquired_utc"],cutoff_utc=f["cutoff_utc"])
    item=dict(id=id,fixture_id=f["fixture"],engine="MCP/fixture",checked_utc=d["checked"],receipt_hash=h,config_hash=f["configuration_sha256"],detail=text,**c);item["row_hash"]=digest(canonical(item))
    bad=[]
    for model,checks in d["models"].items():
        for engine,r in checks.items():
            if r["status"]=="contradiction":
                reason=f"{model} · {engine} · witness disagrees with sealed vector";row=dict(id=digest(canonical([id,reason])),fixture_id=f["fixture"],observed_utc=d["checked"],reason=reason,receipt_hash=h,**c);row["row_hash"]=digest(canonical(row));bad.append(row)
    results={e:dbcall(e,"audit",confirm="append checked rows",tables={"verification_receipts":[item],"contradiction_log":bad}) for e in ("pg","ms")}
    rec=dict(id=id,fixture=f["fixture"],receipt=h,results=results,audit=d);save(STATE/"committed-audits"/(id+".json"),canonical(rec))
    pending.unlink(missing_ok=True);return rec
def csv_import(h,text,expected):
    _,v=published(expected);f=selected(v,h)
    if f is None or len(text)>131072 or f["comparison_csv"]!=text:raise ValueError("CSV differs from the confirmed scientific projection")
    tbl,_=rows_for(dict(v,rows=[f]));keys=("fixtures","model_runs","sealed_forecasts","scoreline_grids","cognitive_instrument_results","verification_receipts")
    return {e:dbcall(e,"append",confirm="append checked rows",tables={k:tbl[k] for k in keys}) for e in ("pg","ms")}
if __name__=="__main__":
    args=sys.argv[1:]
    if args[0]=="verify" and len(args)==4 and args[3]=="--confirmed":r=verify_append(args[1],args[2])
    elif args[0]=="import" and len(args)==4 and args[3]=="--confirmed":r=csv_import(args[1],sys.stdin.buffer.read(131073).decode(),args[2])
    elif args[0]=="gate-context" and len(args)==3:
        from cognitive import gate_context
        r=gate_context(args[1],args[2])
    elif args[0]=="interpret" and len(args)==3:
        from cognitive import explain
        r=explain(args[1],args[2])
    elif args[0]=="export" and len(args)==3:r=export_published(args[1],args[2])
    elif args[0] in ("queue","requests","replay"):r=main(args)
    else:raise ValueError("Unregistered or unconfirmed operation")
    print(ascii_json(r))
