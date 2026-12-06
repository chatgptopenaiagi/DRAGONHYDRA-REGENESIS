import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from storage import utc,HERE,write
from measure import measured
def run(dest):
    rows={}
    with tempfile.TemporaryDirectory(dir=HERE/".tmp") as wd:
        w=Path(wd)
        for arch in ("x86","x64"):
            exe=w/(arch+".exe");m,_,_=measured([r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe","/nologo","/platform:"+arch,"/r:Microsoft.CSharp.dll","/out:"+str(exe),HERE/"providers.cs"],w)
            if m["exit"]:rows[arch]={"status":"compiler_failed"};continue
            for key in ("list","rda","bridge"):
                m,o,_=measured([exe,key],w,9);v=dict(status="verified" if not m["exit"] else "failed",resources=m)
                if key=="list":
                    for tag in ("OLE","ADO"):v[tag]=sorted(set(l[len(tag)+1:] for l in o.splitlines() if l.startswith(tag+" ")))
                elif "FIXED shared-memory sample variance 2.5" in o:v.update(transport="Shared memory",sample_variance=2.5)
                else:v["category"]=next((l for l in o.splitlines() if l.startswith("Failure ")),"timeout_or_unavailable")
                rows[arch+"/"+key]=v
    write(dest/"provider-inventory.json",dict(observation=utc(),results=rows))
if __name__=="__main__":run(Path(sys.argv[1]))
