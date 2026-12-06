"""Compare project bytes with the pre-PFO commit and both screened private inventories."""
from pathlib import Path
import hashlib,json,subprocess
from contextlib import closing
ROOT=Path(__file__).resolve().parents[2]
PREVIOUS="6e1820411db154bbaf85642e40a504ee9aa40e02"

def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def scoped(rel,folder):
    p=ROOT/rel
    if not p.resolve(strict=True).is_relative_to(folder.resolve(strict=True)):raise ValueError("outside scoped inventory")
    for x in [p,*p.parents]:
        if x==ROOT:break
        if x.is_symlink() or x.is_junction():raise ValueError("unexpected link")
    return p
def verify():
    tree=subprocess.check_output(["git","ls-tree","-r","-z",PREVIOUS],cwd=ROOT)
    count=0
    for entry in tree.split(b"\0"):
        if not entry:continue
        meta,path=entry.split(b"\t",1);_,kind,oid=meta.split()
        b=scoped(path.decode(),ROOT).read_bytes()
        if kind!=b"blob" or hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=oid.decode():
            raise ValueError("pre-PFO tracked file differs")
        count+=1
    j=json.loads((ROOT/"evidence/survivor-summary.json").read_bytes());q=ROOT/"quarantine"
    for rel,h in j["private_manifests"].items():
        if sha(scoped(rel,q))!=h:raise ValueError("private inventory changed")
    ji=json.loads((q/"inventory.json").read_bytes());n=0;total=0
    for row in ji["details"]:
        a=row.get("preservation")
        if a:
            f=scoped(a["path"],q/"blobs");h=sha(f)
            if any(x!=h for x in (a["copy_sha256"],a["source_before"],a["source_after"],row["sha256"])) or f.stat().st_size!=row["bytes"]:raise ValueError("screened J copy changed")
            n+=1;total+=row["bytes"]
    if n!=j["quarantine_files"] or total!=j["quarantine_logical_bytes"]:raise ValueError("survivor coverage differs")
    g=subprocess.check_output([__import__("sys").executable,"-I","-B",str(ROOT/"recovery/core-next/verify_copies.py")],text=True).strip()
    return dict(pre_pfo_commit=PREVIOUS,original_tracked_files_matched=count,j_private_files=n,j_private_bytes=total,g_private_check=g,
                original_observatory=sha(ROOT/"results/observed.json"),bundesliga_observatory=sha(ROOT/"research/bundesliga/v1/observatory.json"),
                bundesliga_sqlite=sha(ROOT/"research/bundesliga/v1/experiment.sqlite3"),dynamic_lab_result=sha(ROOT/"research/dpal/results/summary.json"),
                provider_center_receipt=sha(ROOT/"optional/provider-center/ENGINEERING-RECEIPT.json"))
if __name__=="__main__":print(json.dumps(verify()))
