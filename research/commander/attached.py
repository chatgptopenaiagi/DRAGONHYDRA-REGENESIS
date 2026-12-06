"""Client-only access to the named loopback model. No server launch, stop, or configuration."""
from pathlib import Path
import http.client,json,re,sys,threading,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import psutil
from guard import HERE,LOCAL,SCRATCH,check,directory,env,sha,write,utc
from assets import RUNTIME,LARGE
from children import SMI
import subprocess
ALIAS="qwen3-coder-local";PORT=18080
QUESTION="Forecasts [1/4,1/4,3/4,3/4]. Outcomes A=[0,1,1,1] and B=[1,1,0,1]. Compute each mean squared probability error (Brier score). Use denominator 16 and give the integer numerators under keys a and b. Also give denominator. Return JSON only."
REPEAT="For the five numbers 1,2,3,4,5 give count n, mean, population variance v and numeric population standard deviation sd. Output JSON only."
def api(route,data=None,timeout=6):
    if route not in ("/health","/slots","/props","/v1/models","/v1/chat/completions","/apply-template","/tokenize") or (data is not None)!=(route in ("/v1/chat/completions","/apply-template","/tokenize")):raise ValueError("unapproved endpoint or method")
    c=http.client.HTTPConnection("127.0.0.1",PORT,timeout=timeout)
    try:
        c.request("POST" if data else "GET",route,body=json.dumps(data).encode() if data else None,headers={"Content-Type":"application/json"})
        res=c.getresponse();b=res.read(262145)
        if res.status!=200 or len(b)>262144:raise RuntimeError("local endpoint status "+str(res.status))
        return json.loads(b)
    finally:c.close()
def identity():
    listeners=[s for s in psutil.net_connections("tcp") if s.status=="LISTEN" and s.laddr.port==PORT]
    if len(listeners)!=1 or listeners[0].laddr.ip!="127.0.0.1":raise RuntimeError("unexpected listener")
    proc=psutil.Process(listeners[0].pid);reg=json.loads((HERE/"ASSET-REGISTRY.json").read_bytes())
    if check(Path(proc.exe()))!=RUNTIME/"llama-server.exe" or sha(Path(proc.exe()))!=reg["runtime"]["installed"]["llama-server.exe"]:raise RuntimeError("unexpected executable")
    args=proc.cmdline()
    if any(re.match(r"(?i)(?:[a-z]:|\\\\)",x) and Path(x).drive.upper()!="C:" for x in args):raise RuntimeError("external volume argument")
    props=api("/props");registered=reg["models"][LARGE];model=check(Path(props["model_path"]))
    if str(model)!=registered["path"] or model.stat().st_size!=registered["bytes"] or model.stat().st_mtime_ns!=registered["mtime_ns"]:raise RuntimeError("model identity changed")
    if api("/health").get("status")!="ok" or ALIAS not in [r["id"] for r in api("/v1/models")["data"]]:raise RuntimeError("unexpected model")
    slots=api("/slots")
    return proc,dict(pid=proc.pid,started=proc.create_time(),alias=ALIAS,executable=str(RUNTIME/"llama-server.exe"),model_sha256=registered["sha256"],slots=len(slots),context=[s.get("n_ctx") for s in slots],busy=any(s.get("is_processing",True) for s in slots))
def idle():
    for _ in range(15):
        proc,d=identity()
        if not d["busy"]:return proc,d
        time.sleep(4)
    raise RuntimeError("human server busy")
def schema(keys):
    return {"type":"object","properties":{k:{"type":t} for k,t in keys.items()},"required":list(keys),"additionalProperties":False}
def validate(v,k):
    import math
    if k not in ("descriptive","brier"): raise ValueError("unknown probe")
    exp={"a":3,"b":7,"denominator":16} if k=="brier" else {"n":5,"mean":3,"v":2,"sd":math.sqrt(2)}
    if not isinstance(v,dict) or set(v)!=set(exp) or any(type(x) not in (int,float) or abs(x)>1e100 or not math.isfinite(x) for x in v.values()):return "invalid_structure"
    if k=="brier" and any(type(x)!=int for x in v.values()):return "invalid_structure"
    return "verified" if all(abs(v[key]-r)<=(1e-8 if key=="sd" else 0) for key,r in exp.items()) else "contradicted"
def sample(proc,stop,out):
    w=directory(SCRATCH/"gpu-sample");e=env(w)
    while not stop.is_set():
        try:
            t=proc.cpu_times()
            s=subprocess.run([SMI,"--query-gpu=memory.used,utilization.gpu,temperature.gpu,power.draw","--format=csv,noheader,nounits"],env=e,cwd=w,capture_output=True,timeout=3,creationflags=subprocess.CREATE_NO_WINDOW)
            vals=[float(v.strip()) for v in s.stdout.decode().splitlines()[0].split(",")] if not s.returncode else [None]*4
            out.append((t.user+t.system,proc.memory_info().rss,*vals))
        except (psutil.Error,OSError,ValueError,IndexError,subprocess.TimeoutExpired):pass
        stop.wait(.35)
def trial(k):
    if k not in ("brier","descriptive"):raise ValueError("unknown experiment")
    proc,ident=idle();q=QUESTION if k=="brier" else REPEAT;keys=dict(a="integer",b="integer",denominator="integer") if k=="brier" else dict(n="integer",mean="number",v="number",sd="number")
    payload=dict(model=ALIAS,messages=[{"role":"system","content":"Scientific fixture reviewer. Return only the requested JSON. Include at least 10 decimal digits for irrational numbers."},{"role":"user","content":q}],temperature=0,seed=31,max_tokens=116,stream=False,cache_prompt=False,response_format={"type":"json_schema","json_schema":{"name":"observation","strict":True,"schema":schema(keys)}})
    stop=threading.Event();samples=[];watch=threading.Thread(target=sample,args=(proc,stop,samples),daemon=True);watch.start();start=time.monotonic();cpu=proc.cpu_times()
    try:reply=api("/v1/chat/completions",payload,75)
    finally:stop.set();watch.join(4)
    end=proc.cpu_times();elapsed=time.monotonic()-start
    text=reply["choices"][0]["message"]["content"]
    from validation import strict_json
    try:v=strict_json(text)
    except (ValueError,TypeError):v=None
    status=validate(v,k) if reply["choices"][0].get("finish_reason")=="stop" else "incomplete"
    return dict(observed_utc=utc(),experiment=k,identity=ident,status=status,answer=v if status in ("verified","contradicted") else None,
        usage={a:reply.get("usage",{}).get(a) for a in ("prompt_tokens","completion_tokens","total_tokens")},
        timing={a:reply.get("timings",{}).get(a) for a in ("prompt_ms","predicted_ms","predicted_per_second","prompt_per_second")},stop_reason=reply["choices"][0].get("finish_reason"),
        resources=dict(wall_s=round(elapsed,4),server_cpu_delta_s=round(end.user+end.system-cpu.user-cpu.system,4),rss_peak_bytes=max((s[1] for s in samples),default=None),samples=len(samples),
        device_memory_observed_mib=[min((s[2] for s in samples if s[2]!=None),default=None),max((s[2] for s in samples if s[2]!=None),default=None)],device_utilization_peak_pct=max((s[3] for s in samples if s[3]!=None),default=None)),client_only=True)
if __name__=="__main__":
    for key in ("descriptive","brier"):
        rec=trial(key);write(SCRATCH/"latest-probes"/("attached-"+key+".json"),rec);print(key,rec["status"],rec["answer"],flush=True)
