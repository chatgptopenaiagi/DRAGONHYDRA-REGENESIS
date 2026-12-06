from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attached import api,idle,ALIAS
from reference import authorize_tool
from guard import utc
def route(task):
    prompts={"association":"Compare the mean squared error of two matched probability forecasts and their labels.",
             "spread":"Find population variance and standard deviation of five numbers."}
    if task not in prompts: raise ValueError("unknown task")
    _,ident=idle()
    spec={"type":"object","properties":{"tool":{"type":"string","enum":["paired_brier","descriptive_statistics"]}},"required":["tool"],"additionalProperties":False}
    data=api("/v1/chat/completions",dict(model=ALIAS,messages=[{"role":"user","content":"Choose the most appropriate mathematical tool. "+prompts[task]}],
        temperature=0,seed=41,max_tokens=36,stream=False,cache_prompt=False,response_format={"type":"json_schema","json_schema":{"name":"proposal","strict":True,"schema":spec}}),45)
    choice=data["choices"][0]
    from validation import strict_json
    proposal=strict_json(choice["message"]["content"])
    if choice.get("finish_reason")!="stop":raise ValueError("incomplete proposal")
    observed=authorize_tool(task,proposal)
    return dict(observed_utc=utc(),task=task,proposal=proposal,reference=observed,pid=ident["pid"],status="verified",authority="local fixed task and tool registry")
