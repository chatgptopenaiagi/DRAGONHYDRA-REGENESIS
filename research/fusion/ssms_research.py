import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import PS
from storage import HERE,write
from measure import measured
def run(dest):
    with tempfile.TemporaryDirectory(dir=HERE/".tmp") as wd:
        w=Path(wd);m,o,_=measured([PS,"-NoProfile","-File",HERE/"ssms.ps1"],w,20);info=json.loads(o);info["metadata_resources"]=m
        binary=w/"client.exe"
        build,_,_=measured([r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe","/nologo","/platform:x64","/out:"+str(binary),HERE/"ssms_client.cs"],w)
        info["client_compile"]=build
        if not build["exit"]:
            stats,o,_=measured([binary],w,14)
            info["functional"]=dict(resources=stats,msclient="Microsoft.Data.SqlClient verified" in o,smo="SMO verified" in o,diagnostic=[l for l in o.splitlines() if l.startswith("Failure ")])
        from catalog import IDE
        dac=Path(IDE)/"Extensions/Application/Microsoft.SqlServer.Dac.dll"
        exe=w/"model.exe"
        build,out,_=measured([r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe","/nologo","/platform:x64","/reference:"+str(dac),"/reference:"+str(dac.with_name("Microsoft.SqlServer.TransactSql.ScriptDom.dll")),"/reference:"+str(dac.with_name("Microsoft.SqlServer.Dac.Extensions.dll")),"/out:"+str(exe),HERE/"model_probe.cs"],w)
        info["dacfx_compile"]=build
        if not build["exit"]:
            stats,o,_=measured([exe],w,14)
            info["dacfx"]=dict(resources=stats,verified="DacFx synthetic nullability contradiction verified" in o,diagnostic=[l for l in o.splitlines() if l.startswith("Failure ")])
    write(dest/"ssms.json",info)
if __name__=="__main__":run(Path(sys.argv[1]))
