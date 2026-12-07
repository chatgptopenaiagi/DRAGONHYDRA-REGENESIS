"""Native workspace operations. Fixed local instruments, immutable receipts and no cloud clients."""
import asyncio
import json
import math
import os
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE, ROOT, STATE, canonical, check, digest, events, fixed_hash, fixture, ledger, load_supp, mkdir, save, TOL
from store import dbcall
from workflow import verify

ENGINES=("scipy","sympy","r","octave","maxima","gretl","cpp","cuda","sqlite","rust")
FUSION=ROOT/"research/fusion"
FINDINGS=STATE/"scientific-findings"
PROMPT=("For the eight (probability, observed outcome) pairs (0.1,0),(0.2,0),(0.3,1),(0.4,0),"
        "(0.6,1),(0.7,1),(0.8,0),(0.9,1), calculate the mean Brier score and OLS slope of outcome on probability "
        "with an intercept. Return only JSON with numeric fields brier and ols_slope, at least 11 decimal places.")
KEYS=("brier","ols_slope")
def local_receipt(data):
    raw=canonical(data)
    if len(raw)>7000 or not raw.isascii():raise ValueError("Receipt outside storage limits")
    key=digest(raw);path=check(mkdir(FINDINGS)/(key+".json"),ROOT)
    if path.exists() and path.read_bytes()!=raw:raise ValueError("Receipt collision")
    if not path.exists():save(path,raw)
    return {"id":key,"finding":data}

async def measurement(engine):
    from mcp import ClientSession
    from mcp.client.stdio import stdio_client,StdioServerParameters
    if engine not in ENGINES:raise ValueError("Unregistered instrument")
    params=StdioServerParameters(command=sys.executable,args=["-I","-B",str(HERE/"science_tools.py")],
                                 env={k:os.environ[k] for k in ("SystemRoot","WINDIR","ProgramFiles","ProgramFiles(x86)","ProgramData","COMSPEC","PATH") if k in os.environ})
    async with stdio_client(params) as (r,w), ClientSession(r,w) as c:
        init=await c.initialize()
        result=await c.call_tool("calibration_fixture",{"engine":engine})
        if result.is_error:raise RuntimeError("Instrument could not execute the fixed experiment")
        record=result.structured_content or json.loads(result.content[0].text)
        record["mcp_protocol"]=init.protocol_version
        return record

def instrument(engine,claim=None):
    if engine not in ENGINES:raise ValueError("Unregistered instrument")
    try:
        raw=asyncio.run(asyncio.wait_for(measurement(engine),75))
    except (OSError,RuntimeError,ImportError,TimeoutError,ExceptionGroup):
        return {"measurement":{"engine":engine,"observation":{"instrument":engine,"status":"MCP unavailable"}}}
    rec=raw["observation"];status=rec["status"];result={"measurement":raw}
    if status not in ("verified","contradicted"):return result
    finding={"schema":"dhr.finding.v1","experiment":"calibration-eight","classification":status,
             "engine":engine,"observed_utc":rec["observed_utc"],"protocol_sha256":raw["protocol_sha256"],
             "input_sha256":raw["input_sha256"],"reference_receipt_sha256":raw["reference_receipt_sha256"],
             "values":rec.get("values",{}),"failed_endpoints":rec.get("failures",{}),
             "translation_probe":rec.get("translation_probe"),"mcp_protocol":raw["mcp_protocol"]}
    if claim is not None:
        if not isinstance(claim,dict) or set(claim)!=set(KEYS) or any(type(v) not in (float,int) or not math.isfinite(v) for v in claim.values()):
            result["proposal_status"]="Unverified: expected two numeric calibration fields"
        elif status=="verified":
            diff={k:claim[k]-finding["values"][k] for k in KEYS}
            finding.update(proposal=claim,delta=diff,absolute_tolerance=1e-10)
            finding["classification"]="verified" if all(abs(v)<=1e-10 for v in diff.values()) else "rejected_hypothesis"
            result["proposal_status"]=finding["classification"]
    result["receipt"]=local_receipt(finding)
    return result

def require_receipt(key):
    raw=check(FINDINGS/(fixed_hash(key)+".json"),ROOT).read_bytes()
    if digest(raw)!=key:raise ValueError("Finding checksum differs")
    data=json.loads(raw)
    if data["schema"]!="dhr.finding.v1" or data["engine"] not in ENGINES:raise ValueError("Unknown finding")
    return raw

def append(key,confirmation):
    if confirmation!="append/"+key:raise ValueError("Per-receipt approval required")
    body=require_receipt(key).decode("ascii");result={}
    for e in ("pg","ms"):
        try:result[e]=dbcall(e,"finding_append",confirm="append this finding",id=key,body=body)
        except (RuntimeError,OSError):result[e]={"status":"unavailable; retry this receipt after review"}
    return result

def knowledge(key="",after=""):
    if key:fixed_hash(key)
    if after:fixed_hash(after)
    result={}
    for e in ("pg","ms"):
        try:result[e]=dbcall(e,"finding_read",id=key,after=after)
        except (RuntimeError,OSError):result[e]={"status":"unavailable"}
    ids=sorted(p.stem for p in check(FINDINGS,ROOT).glob("*.json") if len(p.stem)==64)
    page=[i for i in ids if (i==key if key else i>after)][:25]
    result["local"]={"count":len(ids),"items":[{"id":i,"finding":json.loads(require_receipt(i))} for i in page]}
    return result

def forecasts():
    with ledger() as (db,_):
        summary=verify(db)
        return {"ledger":summary,"fixtures":[{"receipt":e["hash"],"league":e["payload"]["league"],"names":e["payload"]["names"],"cutoff":e["payload"]["cutoff_utc"]} for e in events(db,"forecast")]}

def kernel(key):
    from diagnostics import diagnostic
    import csv
    sys.path.append(str(ROOT))
    from instruments import calibration, scores
    with ledger() as (db,_):
        summary=verify(db);f=fixture(db,fixed_hash(key));sup=load_supp(key)
        try:
            diag=diagnostic(db,key)
            witness="Fresh local numerical witness"
        except (ImportError,OSError):
            diag={"models":{}}
            witness="Optional numerical witness unavailable; CPU replay matched the complete sealed forecast"
    src=FUSION/"fixture.csv";sha=digest(src.read_bytes())
    if sha!="4d59a1804c06656f74060736385177beacc77e307f136ae0c8e4b77a3c5fd3df":raise ValueError("Calibration fixture changed")
    with src.open() as stream: pairs=[(float(r["p"]),int(r["y"])) for r in csv.DictReader(stream)]
    # The kernel uses the summed multiclass Brier score. Its two-class value is twice binary Brier.
    vals=[scores((1-p,p),y) for p,y in pairs];bins,ece=calibration(pairs)
    return {"receipt":key,"configuration_sha256":f["configuration_sha256"],"supplement_sha256":sup["sha256"] if sup else None,
            "cutoff":f["cutoff_utc"],"verified_models":summary["model_records"],"witness":witness,"numerical_tolerance":TOL,"seed":f["mc_seed"],
            "models":{k:{"p":v["p"],"entropy_bits":v["entropy_bits"],"differences":diag["models"].get(k,{}).get("diff")} for k,v in f["models"].items()},
            "synthetic_calibration":{"input_sha256":sha,"n":len(vals),"binary_brier":sum(b for b,_ in vals)/(2*len(vals)),
            "log_loss":sum(l for _,l in vals)/len(vals),"reliability":bins,"ece":ece}}

def gpu():
    from children import SMI
    try:
        p=subprocess.run([SMI,"--query-gpu=name,temperature.gpu,memory.used,memory.total,power.draw","--format=csv,noheader,nounits"],
                         capture_output=True,timeout=4,creationflags=subprocess.CREATE_NO_WINDOW)
        name,t,used,total,power=p.stdout.decode("ascii").strip().splitlines()[0].split(", ")
        return {"device":name,"temperature_C":float(t),"used_MiB":int(used),"total_MiB":int(total),"power_W":float(power)}
    except (ValueError,OSError,IndexError,subprocess.TimeoutExpired):return {"status":"telemetry unavailable"}

def reference_cpu():
    import csv
    from fractions import Fraction as F
    p=FUSION/"fixture.csv";sha=digest(p.read_bytes())
    if sha!="4d59a1804c06656f74060736385177beacc77e307f136ae0c8e4b77a3c5fd3df":raise ValueError("Calibration fixture changed")
    with p.open() as stream:rows=[(F(r["p"]),int(r["y"])) for r in csv.DictReader(stream)]
    n=len(rows);mean_p=sum(p for p,y in rows)/n;mean_y=F(sum(y for p,y in rows),n)
    slope=sum((p-mean_p)*(y-mean_y) for p,y in rows)/sum((p-mean_p)**2 for p,y in rows)
    brier=sum((p-y)**2 for p,y in rows)/n
    values={"brier":float(brier),"ols_slope":float(slope)}
    return {"measurement":{"engine":"Python fractions","input_sha256":sha,"observation":{"status":"verified" if (brier,slope)==(F(1,5),F(5,6)) else "contradicted","values":values}}}

def execute(req):
    op=req["operation"]
    if op=="history-preview":
        from history_preview import preview
        return preview()
    if op=="forecasts":return forecasts()
    if op=="kernel":return kernel(req["receipt"])
    if op=="gpu":return gpu()
    if op=="instrument":
        engine=req["engine"];r=instrument(engine,req.get("claim"))
        if engine=="cuda" and r["measurement"]["observation"]["status"]!="verified":
            r["cpu_fallback"]=reference_cpu()
        return r
    if op=="stores":
        results={}
        for e in ("pg","ms"):
            try:results[e]=dbcall(e,"scientific_seals")
            except (RuntimeError,OSError):results[e]={"status":"unavailable"}
        return results
    if op=="knowledge":return knowledge(req.get("id",""),req.get("after",""))
    if op=="append":return append(req["id"],req.get("confirmation",""))
    if op in ("local-ai","local-models"):
        from workspace_qwen import discover,ask
        return discover() if op=="local-models" else ask(req["model"],req.get("question",""),req.get("fixture") is True,PROMPT)
    raise ValueError("Unknown scientific operation")

if __name__=="__main__":
    try:
        data=sys.stdin.buffer.read(16385)
        if len(data)>16384:raise ValueError("Oversized input")
        print(json.dumps(execute(json.loads(data)),ensure_ascii=True,allow_nan=False))
    except Exception as e:
        print(json.dumps({"status":"unavailable","reason":type(e).__name__,"operation":"local scientific instrument"}));sys.exit(2)
