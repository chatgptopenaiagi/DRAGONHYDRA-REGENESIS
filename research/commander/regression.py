from pathlib import Path
import os,subprocess,sys,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,ROOT,SCRATCH,check,directory,env
def run():
    dest=directory(SCRATCH/("prior-"+uuid.uuid4().hex))
    work=directory(dest/"temp")
    child=env(work)
    programs=[r"C:\Program Files\Git\cmd",r"C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell",r"C:\Python315",r"C:\Windows\System32",r"C:\Windows",r"C:\Windows\System32\Wbem"]
    child["PATH"]=os.pathsep.join(str(check(Path(p))) for p in programs)
    child["GIT_CONFIG_NOSYSTEM"]="1"
    child["GIT_CONFIG_GLOBAL"]="NUL"
    for p in ("research/fusion/.tmp","research/pfo","optional/provider-center/.tmp"):
        check(ROOT/p,ROOT)
    p=subprocess.run([sys.executable,"-I","-B",ROOT/"research/fusion/accept.py",dest],env=child,cwd=ROOT,timeout=390)
    print(dest,flush=True)
    return p.returncode
if __name__=="__main__":sys.exit(run())
