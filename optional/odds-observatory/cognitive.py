"""Optional bounded interpretation of an as-issued outcome gate, outside the historical dataset."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).parent))
from common import fixed_hash
from operations import published,selected
def explain(receipt,edition):
    from attached import identity,api,ALIAS
    _,v=published(edition);f=selected(v,fixed_hash(receipt))
    _,ident=identity()
    if ident.get("busy"):return {"message":"Local Qwen slot is busy."}
    gates=f["gate"]
    expected=("both" if gates["entropy_block"] and gates["tv_block"] else "entropy" if gates["entropy_block"] else "disagreement" if gates["tv_block"] else "neither")
    schema={"type":"object","properties":{"gate":{"type":"string","enum":["both","entropy","disagreement","neither"]}},"required":["gate"],"additionalProperties":False}
    prompt="Return exactly one JSON object with property gate. When neither condition is true use neither, when both are true use both, when only one is true use entropy or disagreement. Entropy exceeded: "+str(gates["entropy_block"])+". Disagreement exceeded: "+str(gates["tv_block"])+". Reply with one JSON gate classification."
    resp=api("/v1/chat/completions",{"model":ALIAS,"messages":[{"role":"user","content":prompt}],"temperature":0,"seed":31,"max_tokens":256,"cache_prompt":False,"stream":False,"response_format":{"type":"json_schema","json_schema":{"name":"gate","strict":True,"schema":schema}}},timeout=45)
    try:val=json.loads(resp["choices"][0]["message"]["content"])
    except (KeyError,IndexError,TypeError,ValueError):val=None
    if val!={"gate":expected}:return {"message":"AI interpretation withheld: output disagreed with the recorded gate or failed schema validation."}
    return {"message":"Local Qwen gate classification: "+expected+". The recorded policy independently matches. No probabilities were generated."}
