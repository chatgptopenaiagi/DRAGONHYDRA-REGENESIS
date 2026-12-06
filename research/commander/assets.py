from pathlib import Path
import csv,hashlib,json,re,struct,sys,urllib.request,zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,LOCAL,check,sha,write,utc
TAG="b10665"
RUNTIME=LOCAL/"runtime/llama-b10665"
ARCHIVES={"llama-b10665-bin-win-cuda-13.3-x64.zip":"5573a0f58c8cd315c001a68f0ca2c60866352130ba10945a2a403f61916d727e","cudart-llama-bin-win-cuda-13.3-x64.zip":"1462a050eb4c684921ba51dcc4cc488a036674c3e73e9945ee705b854808d03e"}
SMALL="Qwen3-4B-Q4_K_M"
LARGE="Qwen3-Coder-30B-A3B-Instruct-Q4_K_M"
def metadata(url):
    req=urllib.request.Request(url,headers={"User-Agent":"DHR-read-only-provenance"})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req,timeout=12) as res:
        data=res.read(4194305)
        if len(data)>4194304:raise ValueError("metadata bound")
        return json.loads(data)
def runtime():
    evidence={};members={};installed={}
    for name,pin in ARCHIVES.items():
        p=check(LOCAL/"downloads/llama-b10665"/name)
        if sha(p)!=pin:raise ValueError("release archive hash differs")
        with zipfile.ZipFile(p) as z:
            for f in z.infolist():
                n=Path(f.filename).name
                if Path(n).suffix.lower() not in (".dll",".exe"):continue
                with z.open(f) as stream:h=hashlib.file_digest(stream,"sha256").hexdigest()
                if n in members and members[n]!=h:raise ValueError("conflicting release members")
                members[n]=h
        evidence[name]={"sha256":pin,"bytes":p.stat().st_size,"source":"https://github.com/ggml-org/llama.cpp/releases/tag/"+TAG}
    for p in check(RUNTIME).iterdir():
        if p.suffix.lower() not in (".dll",".exe"):continue
        h=sha(p)
        if members.get(p.name)!=h:raise ValueError("unverified installed runtime member")
        installed[p.name]=h
    return dict(archives=evidence,installed=installed,release_files_missing_from_install=sorted(set(members)-set(installed)))
def gguf(p):
    fmt={0:"B",1:"b",2:"H",3:"h",4:"I",5:"i",6:"f",7:"?",10:"Q",11:"q",12:"d"}
    with p.open("rb") as f:
        def num(t):return struct.unpack("<"+t,f.read(struct.calcsize("<"+t)))[0]
        def string(keep):
            n=num("Q")
            if n>8000000:raise ValueError("oversized string")
            if keep:return f.read(n).decode("utf8")
            f.seek(n,1)
        def value(t,keep=False):
            if t==8:return string(keep)
            if t in fmt:return num(fmt[t])
            if t!=9:raise ValueError("unknown metadata type")
            u=num("I");n=num("Q")
            if n>3000000 or u==9:raise ValueError("array limit")
            if u in fmt:f.seek(struct.calcsize("<"+fmt[u])*n,1)
            else:
                for _ in range(n):value(u)
        if f.read(4)!=b"GGUF":raise ValueError("wrong magic")
        version=num("I");tensors=num("Q");count=num("Q");out={}
        if version!=3 or count>10000:raise ValueError("unsupported GGUF")
        for _ in range(count):
            key=string(True);keep=key in ("general.architecture","general.name","general.file_type") or key.endswith((".context_length",".block_count",".expert_count"))
            val=value(num("I"),keep)
            if keep:out[key]=val
        return dict(version=version,tensors=tensors,metadata=out)
def model(name):
    p=check(LOCAL/"models"/name/(name+".gguf"));a=p.stat();h=sha(p);meta=gguf(p);b=p.stat()
    if (a.st_size,a.st_mtime_ns)!=(b.st_size,b.st_mtime_ns):raise ValueError("unstable model")
    base=name.removesuffix("-Q4_K_M");hit=None;attempts=[]
    for org in ("unsloth","lmstudio-community","Qwen","ggml-org","bartowski"):
        repo=org+"/"+base+"-GGUF"
        try:
            d=metadata("https://huggingface.co/api/models/"+repo+"?blobs=true")
            for item in d.get("siblings",[]):
                lfs=item.get("lfs",{})
                if lfs.get("sha256")==h and lfs.get("size")==a.st_size:
                    hit={"repo":repo,"revision":d["sha"],"filename":item["rfilename"],"sha256":h,"license":(d.get("cardData") or {}).get("license"),"url":"https://huggingface.co/"+repo+"/blob/"+d["sha"]+"/"+item["rfilename"]};break
            attempts.append([repo,"match" if hit else "no matching digest"])
        except Exception as e:attempts.append([repo,type(e).__name__])
        if hit:break
    local_pin=check(LOCAL/"config/qwen-model.sha256").read_text().strip().lower()
    return dict(name=name,path=str(p),bytes=a.st_size,mtime_ns=a.st_mtime_ns,sha256=h,local_historical_digest_matches=(local_pin==h),published=hit,publisher_checks=attempts,**meta)
if __name__=="__main__":
    res={"observed_utc":utc(),"runtime":runtime(),"models":{}}
    for n in (SMALL,LARGE):
        rec=model(n);res["models"][n]=rec;print(n,rec["sha256"],rec["published"] and rec["published"]["repo"],flush=True)
    write(HERE/"scratch/latest-probes/ASSET-REGISTRY.json",res)
