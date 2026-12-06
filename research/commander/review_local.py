"""Read the entire fixed synthetic source with Qwen using the existing llama.cpp slot."""
from pathlib import Path
import math
from attached import ALIAS,api,idle,schema
from validation import strict_json
from guard import HERE,sha,utc
def fit(prompt, completion, context):
    if any(type(n)!=int or n<=0 for n in (prompt,completion,context)): raise ValueError("invalid token budget")
    if prompt+completion+32>context: raise ValueError("request exceeds served context including reserve")
def evaluate(value, finish):
    valid=(isinstance(value,dict) and set(value)=={"A","B","correct"} and type(value["correct"])==bool and
           all(type(value[k]) in (int,float) and abs(value[k])<=1 and math.isfinite(value[k]) for k in ("A","B")))
    if not valid or finish!="stop":return "invalid_structure"
    return "verified" if value=={"A":.1875,"B":.4375,"correct":True} else "contradicted"
def run():
    _,ident=idle()
    source=HERE/"forecast.cpp"
    messages=[{"role":"system","content":"Review the synthetic C++ function and built-in fixtures. No tools. Return only JSON."},
              {"role":"user","content":"Calculate its two outputs under keys A and B. State whether it computes mean squared errors correctly under key correct. Source follows.\n"+source.read_text()}]
    template=api("/apply-template",{"messages":messages})["prompt"]
    tokens=api("/tokenize",{"content":template,"add_special":False,"parse_special":True})["tokens"]
    cap=96;ctx=min(ident["context"]);fit(len(tokens),cap,ctx)
    fields={"A":"number","B":"number","correct":"boolean"}
    ans=api("/v1/chat/completions",dict(model=ALIAS,messages=messages,temperature=0,seed=59,max_tokens=cap,
        stream=False,cache_prompt=False,response_format={"type":"json_schema","json_schema":{"name":"review","strict":True,"schema":schema(fields)}}),55)
    ch=ans["choices"][0]
    try:value=strict_json(ch["message"]["content"])
    except (ValueError,TypeError):value=None
    status=evaluate(value,ch.get("finish_reason"))
    return dict(observed_utc=utc(),status=status,reviewer="direct Qwen; same weights as math probes",source_sha256=sha(source),
        rendered_tokens=len(tokens),served_context=ctx,max_completion=cap,reserve=32,usage=ans["usage"],observed=value if status!='invalid_structure' else None,pid=ident["pid"])
