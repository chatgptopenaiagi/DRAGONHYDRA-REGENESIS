"""Execute the user's PowerShell entry point and store a new local acceptance report."""
from pathlib import Path
import json,re,subprocess,sys,time,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,ROOT,SCRATCH,check,directory,sha,put,write,utc
from preserve import prior
PS=Path(r"C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe")
def run():
    from guard import env
    work=directory(SCRATCH/("accept-"+uuid.uuid4().hex));child=env(directory(work/"temp"))
    child["PATH"]=";".join(map(str,[PS.parent,Path(r"C:\Program Files\Git\cmd"),Path(r"C:\Windows\System32"),Path(r"C:\Windows"),Path(r"C:\Python315")]))
    before=prior();stamp=utc();rows=[]
    for action in ("test","experiment","gaussian-offline","gaussian","mcp","gui-smoke","live","status"):
        args=[str(check(PS)),"-NoProfile","-File",str(ROOT/"Commander.ps1"),action]
        start=time.monotonic();p=subprocess.run(args,cwd=ROOT,env=child,capture_output=True,timeout=240)
        text=p.stdout.decode("utf8","replace");err=p.stderr.decode("utf8","replace");count=re.search(r"Ran (\d+) tests?",err)
        entry=dict(action=action,argv=args,exit=p.returncode,elapsed_s=round(time.monotonic()-start,3),tests=int(count[1]) if count else 0)
        if action=="test":put(work/"test-log.txt",(text+err).encode())
        if action in ("gaussian","experiment","mcp","live","gui-smoke") and p.returncode==0:
            entry["result"]=json.loads(text.strip())
            if "receipt" in entry["result"]:
                receipt=check(Path(entry["result"]["receipt"]),SCRATCH);entry["receipt_sha256"]=sha(receipt)
        if p.returncode:entry["error_category"]="entrypoint_failure";put(work/(action+"-error.txt"),(text+err)[:2000].encode())
        rows.append(entry);print(action,p.returncode,entry["tests"],flush=True)
    after=prior();result=dict(started_utc=stamp,ended_utc=utc(),tested_commit=subprocess.check_output([r"C:\Program Files\Git\cmd\git.exe","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                             commands=rows,prior_identical=before==after,prior=after)
    write(work/"acceptance.json",result);print(work,flush=True)
    return 0 if all(r["exit"]==0 for r in rows) and before==after else 1
if __name__=="__main__":sys.exit(run())
