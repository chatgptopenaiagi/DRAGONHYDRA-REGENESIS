"""Capture the bounded local acceptance commands into a fresh output directory."""
import hashlib,json,re,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import ANA,PS
from storage import HERE,write,save,utc
from integrity import ROOT,protected
def run(dest):
    dest.mkdir(parents=True,exist_ok=True)
    before=protected()
    jobs=[(s+" "+arg,[PS,"-NoProfile","-File",ROOT/(s+".ps1"),arg]) for s,arg in [
        ("InstrumentCenter","test"),("Research","test"),("DynamicLab","test"),("Prospective","test"),("ProviderCenter","test"),
        ("ProviderCenter","smoke"),("ProviderCenter","vault-test"),("Prospective","verify"),("InstrumentCenter","reference"),("InstrumentCenter","mcp-smoke")]]
    jobs.extend([("43-card native GUI",[ANA,"-I","-B",HERE/"center.py","--smoke",dest/"center.png"]),
                 ("Godot native interaction",[ANA,"-I","-B",HERE/"viewer.py","--smoke"])])
    commands=[];log=[]
    for name,args in jobs:
        start=time.monotonic();stamp=utc()
        p=subprocess.run(list(map(str,args)),cwd=ROOT,capture_output=True,timeout=90)
        stream=(p.stdout+b"\n"+p.stderr).decode("utf8","replace")
        counts=list(map(int,re.findall(r"^Ran (\d+) tests?",stream,re.M)))
        checks=sum(l.startswith("PASS ") for l in stream.splitlines())
        kept=[l.strip() for l in stream.splitlines() if l.startswith(("test_","PASS ","FAIL ","Ran ","OK","FAILED","Native card"))]
        log+=["\n"+name]+kept
        cmd=dict(name=name,argv=list(map(str,args)),started_utc=stamp,exit=p.returncode,elapsed_s=round(time.monotonic()-start,3),
            checks=sum(counts)+checks,stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),stderr_sha256=hashlib.sha256(p.stderr).hexdigest())
        if name in ("Prospective verify","InstrumentCenter reference","InstrumentCenter mcp-smoke") and p.returncode==0:cmd["observation"]=json.loads(p.stdout.strip().splitlines()[-1])
        commands.append(cmd);print(name,p.returncode,cmd["checks"],flush=True)
    post=protected()
    report=dict(observed_utc=utc(),tested_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        total_checks=sum(c["checks"] for c in commands),commands=commands,original_before=before,original_after=post,protected_identical=before==post)
    write(dest/"acceptance.json",report);save(dest/"test-log.txt",("\n".join(log)+"\n").encode())
    return all(c["exit"]==0 for c in commands) and post==before
if __name__=="__main__":sys.exit(0 if run(Path(sys.argv[1]).resolve()) else 1)
