from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from diagnostics import score_grid
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
import math,subprocess
server=MCPServer("DragonHydra sealed fixture verification",log_level="ERROR")
@server.tool(annotations=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False))
def verify_fixture(receipt:str)->dict:
    """Verify the three score models of one anchored PFO forecast; only its SHA-256 is accepted."""
    fixed_hash(receipt)
    with ledger() as (db,tip):
        f=fixture(db,receipt);s=load_supp(receipt)
    c=protocol()["model"];rows=[];result={}
    for k in GAMES:
        h,a=f["rates"]["dynamic_poisson" if k=="dynamic_dc" else k];rho=c["rho"] if k=="dynamic_dc" else 0
        rows.append((h,a,rho))
    def compare(name,vs):
        if len(vs)!=len(GAMES) or any(len(v)!=3 or any(not math.isfinite(x) for x in v) for v in vs):raise ValueError("Malformed oracle output")
        for k,vec in zip(GAMES,vs):
            d={label:x-f["models"][k]["p"][label] for label,x in zip(LABELS,vec)}
            result.setdefault(k,{})[name]={"status":"pass" if max(map(abs,d.values()))<=TOL else "contradiction","diff":d}
    grids=[score_grid(*r,c) for r in rows]
    compare("SciPy",[x[1] for x in grids])
    for k,g in zip(GAMES,grids):
        if s and g[0]!=s["models"][k]["grid"]:result[k]["SciPy"]["status"]="contradiction"
    cases="".join(",".join(map(str,row))+"\n" for row in rows)
    for name,exe,flags,file in [("R",r"C:\Program Files\R\R-4.6.2\bin\Rscript.exe",["--vanilla"],"oracle.R"),("Octave",r"C:\Users\Administrator\AppData\Local\Programs\GNU Octave\Octave-11.3.0\mingw64\bin\octave-cli.exe",["--no-gui","--no-init-file","--no-site-file","--no-history","--quiet"],"oracle.m")]:
        try:
            if not check(Path(exe)).is_file():raise FileNotFoundError()
            work=mkdir(STATE/"oracle-temp");env={k:os.environ[k] for k in ("SystemRoot","WINDIR","PATH") if k in os.environ}
            env.update({k:str(work) for k in ("TEMP","TMP","HOME","USERPROFILE","APPDATA","LOCALAPPDATA")})
            cp=subprocess.run([exe,*flags,str(PFO/file)],input=cases,text=True,capture_output=True,timeout=22,cwd=work,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
            if cp.returncode:raise RuntimeError("oracle exit "+str(cp.returncode))
            compare(name,[[float(x) for x in line.split(",")] for line in cp.stdout.splitlines() if line.strip()])
        except (FileNotFoundError,OSError,subprocess.TimeoutExpired,RuntimeError) as exc:
            for k in GAMES:result[k][name]={"status":"unavailable","reason":type(exc).__name__}
    return {"fixture":f["fixture"],"receipt":receipt,"ledger_head":tip["head"],"checked":stamp(clock()),"tolerance":TOL,"models":result}
if __name__=="__main__":server.run(transport="stdio")
