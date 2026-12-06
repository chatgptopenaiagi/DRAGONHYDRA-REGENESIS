from pathlib import Path
from fractions import Fraction
import json,sys,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,ROOT,SCRATCH,check,directory,sha,write,utc
from reference import reference
from planner import plan
from ledger import Journal,digest,Conflict
from children import run
def experiment():
    dest=directory(SCRATCH/("experiment-"+uuid.uuid4().hex))
    oracle=reference("association")
    expected={k:float(Fraction(v)) for k,v in oracle.items()}
    job,stdout,_=run([Path(r"C:\Windows\System32\cmd.exe"),"/d","/c",HERE/"compile.cmd"],dest,55)
    try: cpp=json.loads(stdout.splitlines()[-1])
    except (ValueError,IndexError): cpp=None
    native_verified=job["exit"]==0 and cpp==expected
    q=json.loads((HERE/"observed/attached-brier.json").read_bytes())
    from attached import validate
    qagree=validate(q["answer"],"brier")=="verified"
    gram=json.loads((HERE/"observed/connectors.json").read_bytes())["anaconda"]
    ga,gb=(Fraction(int(gram["result"]["rows"][i][i]),gram["divisor"]) for i in [0,1])
    joined=oracle=={"A":str(ga),"B":str(gb)} and qagree and native_verified
    sj=Journal(dest/"journal");sj.register(sha(HERE/"mission.json"))
    allowed=sj.decide("READ_ONLY","reference")
    denied={cat:not sj.decide(cat,"synthetic_receipt") for cat in ("NETWORK","RELEASE","DESTRUCTIVE","PRIVILEGED","unknown")}
    old=sj.action("open","absent");rejected=False;restored=False
    if joined and allowed:
        new=sj.action("verified",old)
        try:sj.action("open",old)
        except Conflict:rejected=True
        restored=sj.action("rollback",new)==old and digest(sj.contents())==old
    rec=dict(schema=1,observed_utc=utc(),mission="DHR-CMD-001",definition_sha256=sha(HERE/"mission.json"),exact=oracle,routing=plan("implementation",False,0),
             compiled={"values":cpp,"resources":job,"source_sha256":sha(HERE/"forecast.cpp"),"verified":native_verified},
             anaconda_gram=gram["result"]["rows"],qwen_observation_sha256=sha(HERE/"observed/attached-brier.json"),
             shortcut="1/16",shortcut_rejected=all(v!="1/16" for v in oracle.values()),delta=str(gb-ga),
             denied=denied,stale_rejected=rejected,rollback_verified=restored,history=sj.history(),ledger_path=str(sj.path),
             status="verified" if joined and restored and rejected and all(denied.values()) else "failed")
    write(dest/"receipt.json",rec)
    return rec
