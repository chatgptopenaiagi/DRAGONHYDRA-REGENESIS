"""Cross-runtime numerical witnesses. The optional tools receive rates only."""
import json
from pathlib import Path
import subprocess
from ledger import HERE, clock, events, instant, protocol
from projection import snapshot, eligible_history
from forecast import LABELS, correct, independent_grid, predictions
from workflow import can_issue

def audit(db):
    c=protocol()["model"];cases=[]
    for h,a,r in [(1.,1.,0.),(.15,4.,-.06),(4.,.15,-.06),(1.6,.9,-.06)]:
        cases.append(((h,a,r),correct(h,a,r,independent_grid(h,a,c))))
    issued=events(db,"forecast")
    estimates=[e["payload"] for e in issued[:36]]
    if not estimates:
        cutoff=clock()
        for e in events(db,"capture"):
            if e["payload"]["mode"]!="live":continue
            rr=snapshot(db,e);hist=eligible_history(rr,instant(e["payload"]["acquired_utc"]))
            estimates.extend(predictions(hist,f,cutoff) for f in rr.values() if can_issue(f,e,cutoff,clock()))
    for est in estimates:
        for name,base,rho in [("static_poisson","static_poisson",0),("dynamic_poisson","dynamic_poisson",0),("dynamic_dc","dynamic_poisson",c["rho"])]:
            cases.append(((*est["rates"][base],rho),[est["models"][name]["p"][k] for k in LABELS]))
    text="".join(",".join(str(x) for x in inputs)+"\n" for inputs,_ in cases)
    programs={"Anaconda SciPy":[r"C:\Users\Administrator\anaconda3\python.exe","-I","-B",str(HERE/"oracle_scipy.py")],
              "R":[r"C:\Program Files\R\R-4.6.2\bin\Rscript.exe","--vanilla",str(HERE/"oracle.R")],
              "GNU Octave":[r"C:\Users\Administrator\AppData\Local\Programs\GNU Octave\Octave-11.3.0\mingw64\bin\octave-cli.exe","--no-gui","--no-init-file","--no-site-file","--no-history","--quiet",str(HERE/"oracle.m")]}
    out={}
    for name,args in programs.items():
        if not Path(args[0]).is_file():
            out[name]={"status":"unavailable"};continue
        run=subprocess.run(args,input=text,text=True,capture_output=True,timeout=60)
        if run.returncode:raise ValueError(name+" oracle failed: "+str(run.returncode)+" "+run.stderr[:300])
        values=[[float(x) for x in line.split(",")] for line in run.stdout.splitlines() if line.strip()]
        import math
        if len(values)!=len(cases) or any(len(v)!=3 or not all(math.isfinite(x) for x in v) for v in values):raise ValueError(name+" output shape")
        error=max(abs(x-y) for v,(_,want) in zip(values,cases) for x,y in zip(v,want))
        if error>1e-10:raise ValueError(name+" oracle discrepancy")
        out[name]={"exit":run.returncode,"cases":len(cases),"probabilities":3*len(cases),"max_abs_error":error,"argv":args,"stderr":run.stderr.strip()}
    if not any("exit" in record for record in out.values()):raise ValueError("no independent oracle ran")
    return out
