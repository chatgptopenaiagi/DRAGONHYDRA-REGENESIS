from pathlib import Path
import hashlib,json,subprocess,sys
from guard import HERE,ROOT,LOCAL,check,sha
BASE="b4c8609612986cd2e05c1ead86ea32b33b0a642a"
def prior():
    git=check(Path(r"C:\Program Files\Git\cmd\git.exe"))
    tree=subprocess.check_output([git,"--no-optional-locks","ls-tree","-r","-z",BASE],cwd=ROOT)
    blobs=0
    for row in tree.split(b"\0"):
        if not row:continue
        header,rel=row.split(b"\t",1)
        p=check(ROOT/rel.decode(),ROOT)
        h=hashlib.sha1(b"blob "+str(p.stat().st_size).encode()+b"\0")
        with p.open("rb") as f:
            while chunk:=f.read(262144):h.update(chunk)
        if h.hexdigest()!=header.split()[-1].decode():raise ValueError("prior lineage differs: "+rel.decode())
        blobs+=1
    r=json.loads((HERE/"RECOVERY.json").read_bytes());count=0
    for rec in r["sources"].values():
        if "sha256" in rec:
            if sha(check(LOCAL/rec["path"],LOCAL))!=rec["sha256"]:raise ValueError("original LocalAI source changed")
            count+=1
    for rec in r["later_baseline"]["selected"]:
        if sha(check(Path(rec["snapshot"]),LOCAL))!=rec["sha256"]:raise ValueError("Golden snapshot changed")
    for group,filename in (("phase8","PHASE8-GOLDEN-MANIFEST.csv"),("later_baseline","GOLDEN-BASELINE-2-MANIFEST.json")):
        if sha(check(Path(r[group]["path"])/filename,LOCAL))!=r[group]["manifest_sha256"]:raise ValueError("Golden manifest changed")
    mem=r["sqlite"]
    if sha(check(Path(mem["path"]),LOCAL))!=mem["sha256"]:raise ValueError("local memory database changed")
    sys.path.insert(0,str(ROOT/"research/fusion"))
    from integrity import verified
    v=verified()
    if v!=json.loads((HERE/"observed/preservation-before.json").read_bytes()):raise ValueError("prior acceptance seal differs")
    return {"prior_commit":BASE,"prior_git_blobs":blobs,"live_localai_source_hashes":count,"later_snapshot_hashes":len(r["later_baseline"]["selected"]),"prior":v}
def verify():
    res=prior()
    manifest=json.loads((HERE/"FROZEN-HASHES.json").read_bytes())
    for name,value in manifest["files"].items():
        if sha(check(ROOT/name,ROOT))!=value:raise ValueError("Commander seal mismatch: "+name)
    return dict(res,commander_files=len(manifest["files"]))
