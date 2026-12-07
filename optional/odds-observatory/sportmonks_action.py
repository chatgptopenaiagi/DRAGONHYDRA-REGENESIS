from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from sportsdb_action import start
from sportmonks_evidence import BASE,view,collect,route
from sportsdb_capture import read_capture
from sportsdb_store import append,reviewable_failure

def run(r,base=BASE,**hooks):
    action=r.get("action")
    if r.get("operation")=="team-window":raise ValueError("Use the bounded Liverpool MCP instrument")
    if action=="view":return view(base,r.get("offset",0))
    if action=="describe":return {"url":route(r["operation"],r.get("options",{}))}
    if action=="capture":
        return collect(r["operation"],r.get("options",{}),r.get("key"),r.get("confirmed") is True,base,**hooks)
    if action=="preview":
        m,raw=read_capture(r["receipt"],base)
        # Native view only. Show normalized evidence and bounded raw text before write confirmation.
        return {"receipt":r["receipt"],"capture":m,"payload_verified":raw is not None,"hash_only_event":reviewable_failure(m,raw),
                "raw_preview":raw[:12000].decode("utf-8","replace") if raw else None,"preview_truncated":bool(raw and len(raw)>12000)}
    if action=="append":return append(r["receipt"],r.get("confirmation",""),base)
    raise ValueError("Unknown Sportmonks action")
if __name__=="__main__":start(run)
