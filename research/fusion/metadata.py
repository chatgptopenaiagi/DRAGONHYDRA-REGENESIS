from pathlib import Path
import importlib.metadata as md,importlib.util,json,platform,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import PS
from measure import measured
from storage import HERE,write
def run(dest):
    with tempfile.TemporaryDirectory(dir=HERE/".tmp") as wd:
        m,out,_=measured([PS,"-NoProfile","-File",HERE/"host_catalog.ps1"],Path(wd),15)
    data=json.loads(out);data["resources"]=m
    data["python"]=platform.python_version()
    data["packages"]={}
    for k in ("numpy","scipy","sympy","pyarrow","duckdb","pyodbc","psycopg","psycopg2","asyncpg","mcp","pandas","matplotlib","psutil"):
        try:v=md.version(k)
        except md.PackageNotFoundError:v=None
        data["packages"][k]=v
    alias=Path.home()/"AppData/Local/Microsoft/WindowsApps/pwsh.exe"
    if alias.is_file():
        with tempfile.TemporaryDirectory(dir=HERE/".tmp") as wd:
            ver,o,_=measured([alias,"-NoProfile","-NonInteractive","-Command","$PSVersionTable.PSVersion.ToString()"],Path(wd))
            result,t,_=measured([alias,"-NoProfile","-NonInteractive","-File",HERE/"db_windows.ps1","adonet"],Path(wd))
        data["desktop_powershell"]=dict(path=str(alias),version=o.strip(),result=json.loads(t),version_resources=ver,query_resources=result)
    write(dest/"host.json",data)
if __name__=="__main__":run(Path(sys.argv[1]))
