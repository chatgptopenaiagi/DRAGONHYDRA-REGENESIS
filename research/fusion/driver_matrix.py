from pathlib import Path
import json,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from storage import HERE,utc,write
from measure import measured
def run(dest):
    rows={}
    with tempfile.TemporaryDirectory(dir=HERE/".tmp") as wd:
        w=Path(wd);compiler=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
        for arch in ("x86","x64"):
            exe=w/(arch+".exe")
            m,_,_=measured([compiler,"/nologo","/platform:"+arch,"/out:"+str(exe),HERE/"driver_arch.cs"],w)
            if m["exit"]:rows[arch]={"status":"compiler_failed","resources":m};continue
            for name in ("old","m17","m18","sqloledb","ole18","ole19")+(("rda",) if arch=="x64" else ()):
                m,out,_=measured([exe,name],w,8)
                try:r=json.loads(out)
                except ValueError:r={"status":"timeout" if m["timed_out"] else "failed"}
                rows[arch+"/"+name]=dict(r,resources=m)
    write(dest/"driver-matrix.json",dict(observed_utc=utc(),keys={"old":"SQL Server ODBC","m17":"Microsoft ODBC 17","m18":"Microsoft ODBC 18","sqloledb":"SQLOLEDB","ole18":"MSOLEDBSQL","ole19":"MSOLEDBSQL19","rda":"SQL Server Native Client RDA 11.0"},probes=rows))
    return rows
if __name__=="__main__":print(json.dumps({k:v["status"] for k,v in run(Path(sys.argv[1])).items()}))
