"""Replay synthetic mathematical definitions without requiring a database connection."""
from pathlib import Path
from fractions import Fraction as F
import csv,importlib.util,json,math,os,re,shutil,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import CAT,ANA,P315
from storage import HERE,save,utc,write,sha
from measure import measured
CFG=json.loads((HERE/"definitions.json").read_bytes())
ENGINES=("sqlite","scipy","sympy","r","octave","gretl","maxima","cpp","cuda","godot","blender","labplot","duckdb","rust","jamovi","scilab")
FIXED="4d59a1804c06656f74060736385177beacc77e307f136ae0c8e4b77a3c5fd3df"
PROTOCOL="9d07aff3a4f46d14d850883b929b1383b141db9220d72d3e9b755e2f0761d85d"
def trend(t):return 1+F(t,2)+F(t%3-1,10)+(3 if t>18 else 0)
def trend_reference():
    ts=range(1,13);mt=F(13,2);my=sum(map(trend,ts))/12
    b=sum((t-mt)*(trend(t)-my) for t in ts)/sum((t-mt)**2 for t in ts)
    a=my-b*mt
    return {name:float(sum(abs(trend(t)-a-b*t) for t in group)/6) for name,group in [("early_mae",range(13,19)),("late_mae",range(19,25))]}
def target(key):
    cal={"brier":.2,"ols_slope":5/6}
    if key in ("r","octave","scipy"):
        return dict(CFG["reference"],**cal,centered_var=2,amplitude=2,rate=.25,beta_var=3/169,logloss=-math.log(.9*.8*.3*.6*.6*.7*.2*.9)/8)
    if key in ("sqlite","duckdb"):return dict({k:CFG["reference"][k] for k in CFG["sql_fields"]},**cal)
    if key=="gretl":return dict(cal,**trend_reference())
    return cal
def compare(values,expected):
    errors={}
    for k,r in expected.items():
        v=values.get(k)
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):errors[k]=None;continue
        tol=0 if k in CFG["integer_fields"] else (1e-7 if k=="optimal_p" else 1e-6 if k in ("rate","amplitude","beta_var","logloss") else 1e-10)
        d=abs(v-r)
        if d>tol:errors[k]=d
    return errors
def command(key,w):
    exe=CAT[key]["exe"]
    if key in ("sqlite","duckdb","scipy"):return [P315 if key=="sqlite" else ANA,"-I","-B",HERE/"suite.py",key]
    if key=="sympy":return [ANA,"-I","-B",HERE/"math_python.py",key]
    if key=="r":return [exe,"--vanilla","suite.R"]
    if key=="octave":return [exe,"--no-gui","--no-site-file","--no-init-file","--no-history","--quiet","suite.m"]
    if key=="gretl":return [exe,"-b","math.inp"]
    if key=="maxima":return ["cmd","/d","/c",exe,"--very-quiet","--batch=math.mac"]
    if key=="cuda":return [P315,"-I","-B",HERE/"gpu_reference.py"]
    if key=="cpp":return ["cmd","/d","/c",HERE/"native_build.cmd"]
    if key=="godot":return [exe,"--headless","--path",w,"--log-file",w/"godot.log","--script",w/"godot_math.gd","--",w/"fixture.csv"]
    if key=="blender":return [exe,"--background","--factory-startup","--disable-autoexec","-t","1","--python-exit-code","1","--python",HERE/"surface.py"]
    if key=="labplot":return [exe,"risk.csv","--output","risk.png","--no-gui","--xlabel","Coverage","--ylabel","Brier risk"]
    raise ValueError("unsupported experiment")
def fixture_source(dest):
    if sha(HERE/"fixture.csv")!=FIXED or sha(HERE/"definitions.json")!=PROTOCOL:raise ValueError("frozen input mismatch")
    for p in (dest/"exchange.csv",HERE/"observed/exchange.csv",HERE/"fixture.csv"):
        if p.is_file():
            if sha(p)!=FIXED:raise ValueError("exchange hash mismatch")
            return p
def risk_csv(fixture):
    rows=[(F(r["p"]),int(r["y"])) for r in csv.DictReader(fixture.read_text().splitlines())]
    lines=["coverage,brier"]
    for cutoff in sorted({max(p,1-p) for p,_ in rows},reverse=True):
        kept=[(p-y)**2 for p,y in rows if max(p,1-p)>=cutoff]
        lines.append(f"{len(kept)/len(rows):.8f},{float(sum(kept)/len(kept)):.8f}")
    return ("\n".join(lines)+"\n").encode()
def prepare(w,source):
    for name in ("fixture.csv","definitions.json","math.R","suite.R","math.m","suite.m","math.inp","break.inp","math.mac","godot_math.gd"):
        shutil.copyfile(source if name=="fixture.csv" else HERE/name,w/name)
    for k in ("x","y"):(w/(k+".txt")).write_text("\n".join(map(str,CFG[k]))+"\n")
    (w/"temporal.csv").write_text("t,y\n"+"".join(f"{t},{float(trend(t)):.1f}\n" for t in range(1,25)))
    (w/"risk.csv").write_bytes(risk_csv(source))
    (w/"project.godot").write_text('config_version=5\n[application]\nconfig/name="Regenesis synthetic controls"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
def parse(key,out,w,dest):
    if key in ("blender","labplot"):
        filename="brier-surface.png" if key=="blender" else "risk.png";p=w/filename
        if not p.is_file() or p.read_bytes()[:8]!=b"\x89PNG\r\n\x1a\n":return {"status":"no_verified_export"}
        from PIL import Image
        with Image.open(p) as im:
            im.load();size=im.size
            if min(size)<32 or not any(a!=b for a,b in im.convert("RGB").getextrema()):return {"status":"invalid_image"}
        if key=="blender" and "FUSION_SURFACE 1089 1024" not in out:return {"status":"mesh_marker_missing"}
        save(dest/filename,p.read_bytes())
        return {"status":"verified","artifact":filename,"pixels":size,"sha256":sha(p)}
    if key=="godot":return {"status":"verified" if "FUSION_GODOT rows=8 brier=0.2" in out else "missing_scene_evidence","rows":8 if "rows=8" in out else None}
    if key in ("r","octave","maxima","gretl"):
        marker=re.search(r"^FUSION\s+(\S+)\s+(\S+)(?:\s+0)?\s*$",out,re.M)
        values={"brier":float(F(marker[1])),"ols_slope":float(F(marker[2]))} if marker else {}
        values.update({k:float(v) for k,v in re.findall(r"^METRIC (\w+) ([-+.\deE]+)\s*$",out,re.M)})
        if key=="maxima":values["symbolic"]=next((l.split()[1:] for l in out.splitlines() if l.startswith("SYMBOLIC ")),[])
        if key=="r":values["packages"]=next((l.split(None,1)[-1].strip().split(",") for l in out.splitlines() if l.startswith("PACKAGES ")),[])
    else:values=json.loads(out)
    expected=target(key);errors=compare(values,expected)
    if key in ("sympy","maxima") and values.get("symbolic")!=["0","2","1/6"]:errors["exact_identity"]=None
    result=dict(status="verified" if not errors else "contradicted",values=values,failures=errors,
                endpoints=len(expected),max_abs_error=max((abs(values[k]-v) for k,v in expected.items() if isinstance(values.get(k),(float,int))),default=None))
    if "raw_var" in values:result["translation_probe"]={"status":"contradicted" if abs(values["raw_var"]-2)>1e-10 else "verified","expected":2,"raw":values["raw_var"],"centered":values["centered_var"]}
    return result
def run_one(key,dest):
    if key not in ENGINES:raise ValueError("unregistered engine")
    dest.mkdir(parents=True,exist_ok=True);start=utc();source=fixture_source(dest)
    base=dict(observed_utc=start,instrument=key,input_sha256=sha(source))
    if key in ("rust","jamovi","scilab") or (key=="duckdb" and importlib.util.find_spec("duckdb") is None):
        return dict(base,status="skipped",reason="No supported local runtime detected" if not CAT[key]["exe"] else "Batch adapter unavailable")
    if not CAT[key]["exe"] and key!="duckdb":return dict(base,status="skipped",reason="No executable detected")
    tmp=HERE/".tmp";tmp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp,ignore_cleanup_errors=True) as wd:
        w=Path(wd);prepare(w,source)
        env={"QT_QPA_PLATFORM":"offscreen","MAXIMA_USERDIR":str(w),"R_USER":str(w),"GRETL_DOTDIR":str(w),"CUDA_CACHE_DISABLE":"1"}
        if key=="blender":env["OCIO"]=""
        if key in ("godot","blender","labplot","gretl","octave","maxima"):env.update(APPDATA=str(w),LOCALAPPDATA=str(w),HOME=str(w))
        try:meta,out,err=measured(command(key,w),w,timeout=45 if key in ("cpp","blender","maxima") else 25,extras=env)
        except (OSError,ValueError) as e:return dict(base,status="launch_failed",exception=type(e).__name__)
        if meta["exit"]!=0 or meta["timed_out"]:
            # Raw output is never part of a database receipt. Synthetic console excerpts only in isolated debugging.
            return dict(base,status="timeout" if meta["timed_out"] else "execution_failed",resources=meta)
        try:data=parse(key,out,w,dest)
        except (ValueError,TypeError,KeyError,OSError) as e:data=dict(status="invalid_output",exception=type(e).__name__)
        return dict(base,resources=meta,**data)
def cycle(dest,local_db=True):
    rows={}
    for k in ENGINES:
        if k=="cpp" and not local_db:
            rows[k]=dict(status="skipped",reason="Native diagnostic requires explicit local database run");continue
        rows[k]=run_one(k,dest);print(k,rows[k]["status"],flush=True)
    save(dest/"risk.csv",risk_csv(fixture_source(dest)))
    write(dest/"science.json",{"schema":1,"observed_utc":utc(),"engines":rows})
    return rows
if __name__=="__main__":cycle(Path(sys.argv[1]).resolve())
