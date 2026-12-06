from pathlib import Path
import collections,json,os,re,sys,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,LOCAL,ROOT,SCRATCH,directory,check,sha,utc
from children import SMI,run
from attached import identity
def scan():
    from recovery import SKIP
    counts=collections.Counter();sdks=[];errors=[]
    def err(e):errors.append(type(e).__name__)
    for base,dirs,files in os.walk(check(LOCAL),onerror=err):
        bp=Path(base)
        dirs[:]=[d for d in dirs if d.lower() not in SKIP and not (bp/d).lstat().st_file_attributes&1024]
        if bp.name.lower() in ("copilot-sdk","codex-sdk","github_copilot_sdk","openai_codex_sdk") and "package.json" in files:
            sdks.append(str(bp.relative_to(LOCAL)))
        for f in files:
            suffix=Path(f).suffix.lower()
            if suffix in (".bak",".trn",".mdf",".ldf",".sqlite",".sqlite3",".db",".bacpac",".dacpac"):
                if not (bp/f).lstat().st_file_attributes&1024:counts[suffix]+=1
    w=directory(SCRATCH/("metadata-"+uuid.uuid4().hex));proc,ident=identity()
    m,o,e=run([SMI,"--query-compute-apps=pid,used_gpu_memory","--format=csv,noheader,nounits"],w,6)
    own=[x.split(",")[1].strip() for x in o.splitlines() if "," in x and x.split(",")[0].strip()==str(proc.pid)]
    ms=check(ROOT.parent/"MICROSOFT-CLI-FUSION");reg={}
    for rel in ("package.json","server.mjs","tools/codex-client.py","tools/copilot-test.py","CODEX-CLIENT-RECEIPTS.json","MCP-RECEIPT.json"):
        p=check(ms/rel,ms);reg[rel]=dict(sha256=sha(p),bytes=p.stat().st_size)
    sdkpkgs={}
    for base in (Path(r"C:\Users\Administrator\AppData\Roaming\npm\node_modules"),ms/"node_modules",LOCAL/"MCP/node_modules"):
        for package in ("@github/copilot-sdk","@openai/codex-sdk"):
            sdkpkgs[str(base/package)]=check(base/package/"package.json").is_file()
    return dict(observed_utc=utc(),localai_database_filename_extensions=dict(counts),walk_errors=errors,
          scope="Filename extension inventory only; contents, ownership, restorability and backup currency unverified.",localai_sdk_named_packages=sdks,
          current_sdk_package_manifests=sdkpkgs,microsoft_fusion_sources=reg,
          build_tools_environment_script=check(Path(r"C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\Common7\Tools\VsDevCmd.bat")).is_file(),
          gpu_process=dict(pid=proc.pid,listed=bool(own),reported_memory_mib=int(own[0]) if own and own[0].isdigit() else None,query_exit=m["exit"]),
          registered_cli_services="observed/discovery.json")
