"""Fixed native commands; key material is accepted only via an anonymous standard-input pipe."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sportsdb_capture as log
from sportsdb_http import destination

def run(r,base=log.BASE,**hooks):
    action=r.get("action")
    if action=="view":return log.snapshot(base,offset=r.get("offset",0),**{k:v for k,v in hooks.items() if k=="clock"})
    if action=="describe":return {"url":destination(r["tier"],r["operation"],r["query"])}
    if action=="capture":
        return log.capture(r["tier"],r["operation"],r["query"],r.get("key"),r.get("confirmed") is True,base,**hooks)
    if action=="verify":
        m,raw=log.read_capture(r["receipt"],base)
        return {"receipt":r["receipt"],"payload_verified":raw is not None,**m}
    if action=="append":
        from sportsdb_store import append
        return append(r["receipt"],r.get("confirmation",""),base)
    raise ValueError("Unknown evidence action")

def start(handle):
    try:
        data=sys.stdin.buffer.read(8193)
        if len(data)>8192:raise ValueError()
        result=handle(json.loads(data))
        print(json.dumps(result,ensure_ascii=True,allow_nan=False))
    except Exception as e:
        # Never include arguments, query strings, provider response text, headers or input.
        print(json.dumps({"status":"invalid_input" if isinstance(e,ValueError) else "local_evidence_unavailable"}))
if __name__=="__main__":start(run)
