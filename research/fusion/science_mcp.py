"""Offline bounded science tools. No user-supplied paths, SQL, commands or engine arguments."""
from pathlib import Path
import json,sys
from typing import Literal
sys.path.insert(0,str(Path(__file__).resolve().parent))
from storage import HERE,sha
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
server=MCPServer("Regenesis mathematical laboratory",log_level="ERROR")
readonly=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False)
@server.tool(annotations=readonly)
def instruments()->dict:
    """Return local instrument names and their most recent sealed classifications."""
    data=json.loads((HERE/"CAPABILITY-REGISTRY.json").read_bytes())
    return {"instruments":{k:v["status"] for k,v in data["instruments"].items()}}
@server.tool(annotations=readonly)
def statistics()->dict:
    """Run the registered five-value descriptive experiment using independent standard Python statistics."""
    import statistics as s
    xs=json.loads((HERE/"definitions.json").read_bytes())["x"]
    return dict(n=len(xs),mean=s.mean(xs),var_sample=s.variance(xs),var_pop=s.pvariance(xs),sd_sample=s.stdev(xs),sd_pop=s.pstdev(xs))
@server.tool(annotations=readonly)
def verify_experiment(engine:Literal["scipy","octave","r","sqlite","gretl","maxima","cuda"])->dict:
    """Check a recorded engine observation against the locked numerical reference."""
    from lab import compare,target
    rec=json.loads((HERE/"observed/science.json").read_bytes())["engines"][engine]
    return {"observed_status":rec["status"],"numeric_errors":compare(rec.get("values",{}),target(engine))}
@server.tool(annotations=readonly)
def artifact(kind:Literal["risk_curve","human_evidence","experiments"])->dict:
    """Return one small fixed public-to-this-workspace synthetic artifact with SHA-256."""
    p=HERE/{"risk_curve":"observed/risk.csv","human_evidence":"human-evidence.json","experiments":"experiments.json"}[kind]
    if p.stat().st_size>32768:raise ValueError("artifact exceeds size limit")
    return {"name":p.name,"sha256":sha(p),"text":p.read_text(encoding="utf-8")}
if __name__=="__main__":server.run(transport="stdio")
