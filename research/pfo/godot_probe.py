"""Optional Godot projection from a verified offline JSON view in project scratch."""
from pathlib import Path
import tempfile,hashlib,subprocess,sys,shutil,json,os
here=Path(__file__).resolve().parent
exe=Path(r"C:\GODOT\Godot_v4.7.2-stable_win64.exe")
if sys.argv[1:] not in (["check"],["show"]):raise SystemExit("use check or show")
with exe.open("rb") as f:h=hashlib.file_digest(f,"sha256").hexdigest()
if h!="ab1824f85bfd8e0e4128182c000c4003a3e042245b2967848d089b2a04b22424":raise ValueError("unverified Godot binary")
scratch=here/".tmp";scratch.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=scratch) as name:
    tmp=Path(name);project=tmp/"project";project.mkdir()
    (project/"project.godot").write_text('config_version=5\n[application]\nconfig/name="Prospective receipt viewer"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
    shutil.copyfile(here/"godot_view.gd",project/"view.gd")
    view=subprocess.check_output([sys.executable,"-I","-B","-X","utf8",str(here/"run.py"),"export"])
    data=json.loads(view);expected=sum(3*len(f["models"]) for f in data["forecasts"])
    (tmp/"view.json").write_bytes(view)
    env=dict(os.environ)
    for key in ("APPDATA","LOCALAPPDATA","TEMP","TMP"):
        d=tmp/key;d.mkdir();env[key]=str(d)
    check=sys.argv[1]=="check";log=tmp/"render.log"
    args=[str(exe)]+(["--headless"] if check else [])+["--path",str(project),"--script","res://view.gd","--log-file",str(log),"--",str(tmp/"view.json")]+(["--check"] if check else [])
    cp=subprocess.run(args,cwd=project,env=env,capture_output=True,timeout=30 if check else None)
    msg=(cp.stdout+cp.stderr).decode("utf-8","replace")+"\n"+(log.read_text(encoding="utf-8",errors="replace") if log.exists() else "")
    if cp.returncode or "SCRIPT ERROR:" in msg or check and f"PFO verified displayed cells={expected}" not in msg:raise ValueError(msg[-1600:])
    print(json.dumps({"mode":sys.argv[1],"expected_cells":expected,"executable_sha256":h,"exit":cp.returncode}))
