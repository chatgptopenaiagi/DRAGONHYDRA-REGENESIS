from pathlib import Path
import tempfile,sys,os,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import CAT
from storage import HERE
def view(smoke=False):
    with tempfile.TemporaryDirectory(dir=HERE/".tmp",ignore_cleanup_errors=True) as wd:
        w=Path(wd);(w/"project.godot").write_text('config_version=5\n[application]\nconfig/name="Regenesis calibration"\n')
        args=[CAT["godot"]["exe"],"--path",str(w),"--rendering-method","gl_compatibility","--log-file",str(w/"window.log"),"--script",str(HERE/"risk_view.gd")]
        if smoke:args+=["--","--smoke"]
        env=dict(os.environ,APPDATA=wd,LOCALAPPDATA=wd,TEMP=wd,TMP=wd)
        p=subprocess.run(args,env=env,cwd=w,capture_output=True,timeout=18 if smoke else None)
        if smoke:return p.returncode==0 and b"FUSION_INTERACTION excess=0.25" in p.stdout
        return p.returncode==0
if __name__=="__main__":sys.exit(0 if view("--smoke" in sys.argv) else 1)
