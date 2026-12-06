"""Independent exact arithmetic and deterministic routing for registered synthetic tasks."""
from fractions import Fraction
import json
from guard import HERE
TOOLS={"association":"paired_brier","spread":"descriptive_statistics"}
def reference(task):
    if task=="spread":
        import statistics as s
        return {"n":5,"mean":3,"v":s.pvariance(range(1,6)),"sd":s.pstdev(range(1,6))}
    if task!="association": raise ValueError("unknown mission")
    f=json.loads((HERE/"mission.json").read_bytes())["fixtures"]
    p=[Fraction(x,f["denominator"]) for x in f["numerators"]]
    result={}
    for key in ("A","B"):
        y=f[key]
        if len(y)!=len(p) or any(type(i)!=int or i not in (0,1) for i in y): raise ValueError("invalid outcome")
        result[key]=sum((x-t)**2 for x,t in zip(p,y,strict=True))/len(p)
    return {k:str(v) for k,v in result.items()}
def authorize_tool(task, proposal):
    if task not in TOOLS or type(proposal)!=dict or proposal!={"tool":TOOLS[task]}:
        raise ValueError("tool does not match registered mission")
    return reference(task)
