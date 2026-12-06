"""One local model tool request, one approved MCP call, one bounded final response."""
from pathlib import Path
import asyncio,json,re,sys,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import ROOT,HERE,SCRATCH,directory,sha,utc
from attached import api,idle,ALIAS,schema
from validation import strict_json
from interop import inspect
from gaussian import sql_fixture
NAME="verify_gaussian_square";ARGS={"experiment":"DHR-GSQ-001"}
TOOL={"type":"function","function":{"name":NAME,"description":"Independently verify the registered centered Gaussian square moments and sampling experiment.",
      "parameters":{"type":"object","properties":{"experiment":{"type":"string","enum":["DHR-GSQ-001"]}},"required":["experiment"],"additionalProperties":False}}}
def accepted(calls,finish_reason):
    if finish_reason!="tool_calls":raise ValueError("incomplete tool request")
    if type(calls)!=list or len(calls)!=1:raise ValueError("expected exactly one tool request")
    c=calls[0]
    if type(c)!=dict or type(c.get("function"))!=dict:raise ValueError("invalid tool envelope")
    if c.get("type")!="function" or type(c.get("id"))!=str or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",c["id"]) or c.get("function",{}).get("name")!=NAME:raise ValueError("unapproved tool request")
    if strict_json(c["function"]["arguments"])!=ARGS:raise ValueError("invalid experiment parameters")
    return c["id"]
async def invoke(work):
    baseline=await inspect(ROOT/"research/fusion/science_mcp.py",[("verify_experiment",{"engine":"scipy"},True)],work)
    if baseline["calls"][0]["value"]["numeric_errors"]:raise ValueError("prior scientific baseline disagrees")
    result=await inspect(HERE/"commander_mcp.py",[(NAME,ARGS,True),("localai_capabilities",{},True)],work)
    result["prior_science"]=baseline["calls"][0]["value"]
    return result
def run():
    work=directory(SCRATCH/("gaussian-"+uuid.uuid4().hex))
    _,identity=idle()
    messages=[{"role":"system","content":"You are a mathematical investigator. Ask the supplied scientific instrument for independent evidence before answering. Use its registered experiment. Do not generate SQL or run code."},
              {"role":"user","content":"Check Y=X squared for X centered Gaussian with standard deviations 1 and 2. Request the verification instrument."}]
    msg=api("/v1/chat/completions",dict(model=ALIAS,messages=messages,tools=[TOOL],tool_choice="auto",parallel_tool_calls=False,
        temperature=0,seed=89,max_tokens=120,stream=False,cache_prompt=False),65)
    choice=msg["choices"][0];calls=choice["message"].get("tool_calls")
    result=dict(observed_utc=utc(),identity=identity,prompt_tokens=msg["usage"]["prompt_tokens"],finish_reason=choice["finish_reason"],model_requested=False)
    try:cid=accepted(calls,choice.get("finish_reason"))
    except (ValueError,TypeError,KeyError):
        return dict(result,status="unverified",reason="model did not request exactly the permitted tool")
    result.update(model_requested=True,accepted_tool=NAME,validated_arguments=ARGS)
    mcp=asyncio.run(asyncio.wait_for(invoke(work),35))
    out=mcp["calls"][0]["value"];result.update(mcp_protocol=mcp["protocol"],available_tools=mcp["tools"],instrument=out,sql_server=sql_fixture(),prior_science=mcp["prior_science"],localai_evidence=mcp["calls"][1]["value"])
    # Only small verified numerical fields enter the model's second request.
    evidence={str(r["sigma"]):{"mean":r["mean"],"variance":r["variance"]} for r in out["rows"]}
    msgs=messages+[{"role":"assistant","content":None,"tool_calls":[{"id":cid,"type":"function","function":{"name":NAME,"arguments":json.dumps(ARGS)}}]},
                   {"role":"tool","tool_call_id":cid,"content":json.dumps(evidence)},{"role":"user","content":"Report mean and variance of Y at sigma=1 and sigma=2 under keys mean1,var1,mean2,var2."}]
    keys=dict.fromkeys(("mean1","var1","mean2","var2"),"number")
    answer=api("/v1/chat/completions",dict(model=ALIAS,messages=msgs,temperature=0,seed=89,max_tokens=85,stream=False,cache_prompt=False,
               response_format={"type":"json_schema","json_schema":{"name":"moments","strict":True,"schema":schema(keys)}}),60)
    ch=answer["choices"][0]
    try:v=strict_json(ch["message"]["content"])
    except (TypeError,ValueError):v=None
    valid=isinstance(v,dict) and set(v)==set(keys) and all(type(x) in (float,int) and abs(x)<1e10 for x in v.values())
    result["model_returned"]=v if valid else None
    result["model_interpretation"]="verified" if valid and ch["finish_reason"]=="stop" and v=={"mean1":1,"var1":2,"mean2":4,"var2":32} else "contradicted" if valid else "invalid_structure"
    result["status"]="verified" if out["analytic_status"]=="verified" and out["simulation_status"]=="within_preregistered_bounds" and result["sql_server"]["status"]=="verified" and result["model_interpretation"]=="verified" else "partial"
    return result
