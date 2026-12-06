from pathlib import Path
import hashlib,json,subprocess,sys
from storage import HERE,sha
ROOT=HERE.parent.parent
BASE="8e6f1d10f3f1d1cac9f5d6c8bbbbda919c58d96b"
def protected():
    tree=subprocess.check_output(["git","ls-tree","-r","-z",BASE],cwd=ROOT);n=0
    for line in tree.split(b"\0"):
        if not line:continue
        meta,rel=line.split(b"\t",1);_,kind,expected=meta.split()
        p=ROOT/rel.decode("utf8")
        if not p.resolve(strict=True).is_relative_to(ROOT.resolve()) or p.is_symlink() or p.is_junction():raise ValueError("unexpected path")
        b=p.read_bytes()
        if kind!=b"blob" or hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=expected.decode():raise ValueError("protected file mismatch: "+rel.decode())
        n+=1
    seal=json.loads((ROOT/"research/pfo/FIRST-SEAL.json").read_bytes());live=sha(ROOT/"research/pfo/live/observatory.sqlite3")
    if seal["model_records"]!=180 or seal["forecast_bundles"]!=18 or live!=seal["sqlite_at_seal_sha256"]:raise ValueError("first-seal snapshot differs; inspect any authorized later reconciliation")
    sys.path.insert(0,str(ROOT/"research/pfo"));import prior_integrity
    old=prior_integrity.verify()
    return dict(pre_fusion_commit=BASE,matched_git_blobs=n,first_seal_sha256=sha(ROOT/"research/pfo/FIRST-SEAL.json"),
        sealed_database_expected=seal["sqlite_at_seal_sha256"],observed_database_sha256=live,forecasts=180,fixtures=18,prior=old)
def verified():
    manifest=json.loads((HERE/"FROZEN-HASHES.json").read_bytes())
    for name,digest in manifest["files"].items():
        p=(HERE/name).resolve(strict=True)
        if not p.is_relative_to(HERE) or sha(p)!=digest:raise ValueError("artifact hash mismatch: "+name)
    return dict(frozen_fusion_files=len(manifest["files"]),protected=protected())
