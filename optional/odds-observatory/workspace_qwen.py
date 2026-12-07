"""Client-only access to the registered llama.cpp listener on 127.0.0.1:18080."""
import json
import re
from pathlib import Path
import psutil
from attached import api, PORT
from assets import SMALL,LARGE,RUNTIME
from guard import HERE,check,sha

def identity():
    listeners=[s for s in psutil.net_connections("tcp") if s.status=="LISTEN" and s.laddr.port==PORT]
    if len(listeners)!=1 or listeners[0].laddr.ip!="127.0.0.1":raise ValueError("No verified loopback listener")
    proc=psutil.Process(listeners[0].pid)
    registry=json.loads((HERE/"ASSET-REGISTRY.json").read_bytes())
    exe=check(Path(proc.exe()))
    if exe!=RUNTIME/"llama-server.exe" or sha(exe)!=registry["runtime"]["installed"]["llama-server.exe"]:raise ValueError("Unknown runtime")
    if any(arg.split("=")[0] in ("--agent","--tools","--mcp-servers-config","--mcp-servers-json") for arg in proc.cmdline()):
        raise ValueError("Tool-enabled runtime is outside the proposal interface")
    props=api("/props");model_path=check(Path(props["model_path"]))
    names=[k for k in (LARGE,SMALL) if registry["models"][k]["path"]==str(model_path)]
    if len(names)!=1:raise ValueError("Unknown model")
    key=names[0];info=registry["models"][key];st=model_path.stat()
    if st.st_size!=info["bytes"] or st.st_mtime_ns!=info["mtime_ns"]:raise ValueError("Model metadata differs")
    if api("/health").get("status")!="ok":raise ValueError("Endpoint is not ready")
    aliases=api("/v1/models")["data"];slots=api("/slots")
    if len(aliases)!=1 or not slots:raise ValueError("Ambiguous served model")
    alias=aliases[0]["id"]
    if not isinstance(alias,str) or not re.fullmatch(r"[a-zA-Z0-9._/-]{1,160}",alias):raise ValueError("Invalid runtime identity")
    return {"model":"30B" if key==LARGE else "4B","alias":alias,"sha256":info["sha256"],"context":min(s["n_ctx"] for s in slots),
            "busy":any(s.get("is_processing",True) for s in slots),"pid":proc.pid}

def discover():
    result={"endpoint":"http://127.0.0.1:18080/v1","30B":"Not served","4B":"Not served"}
    try:
        ident=identity();result[ident["model"]]="Busy" if ident["busy"] else "Ready";result["identity"]=ident
    except (OSError,ValueError,RuntimeError,KeyError,psutil.Error):result["status"]="Verified endpoint unavailable"
    return result

def ask(model,question,fixture,prompt):
    if model not in ("30B","4B"):raise ValueError("Unregistered local model")
    observed=discover();ident=observed.get("identity",{})
    if ident.get("model")!=model or ident.get("busy"):return {"status":observed[model],"model":model,"fallback":"Local mathematical instruments available"}
    question=prompt if fixture else question.strip()
    if not question or len(question.encode())>min(4096,ident["context"]-480):return {"status":"Question exceeds the available local context, or is empty"}
    payload={"model":ident["alias"],"messages":[{"role":"system","content":"You are a local scientific reviewer. Return a proposal only. You have no tools."},{"role":"user","content":question}],
             "temperature":0,"seed":31,"max_tokens":240,"stream":False,"cache_prompt":False}
    if fixture:
        schema={"type":"object","properties":{k:{"type":"number"} for k in ("brier","ols_slope")},"required":["brier","ols_slope"],"additionalProperties":False}
        payload["response_format"]={"type":"json_schema","json_schema":{"name":"calibration","strict":True,"schema":schema}}
    res=api("/v1/chat/completions",payload,80);item=res["choices"][0];reply=item["message"]["content"]
    if not isinstance(reply,str) or len(reply)>12000:return {"status":"Invalid or oversized local reply"}
    result={"status":"Proposal" if item.get("finish_reason")=="stop" else "Incomplete proposal","reply":reply,"model":model,"identity":ident}
    if fixture and result["status"]=="Proposal":
        try:
            from validation import strict_json
            v=strict_json(reply)
            if set(v)=={"brier","ols_slope"} and all(type(x) in (int,float) and abs(x)<1e10 for x in v.values()):result["claim"]=v
        except (ValueError,TypeError):pass
    return result
