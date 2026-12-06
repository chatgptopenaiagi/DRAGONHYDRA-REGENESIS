"""A separate diagnostic after the erroneous whole-source review; verify every label association."""
from fractions import Fraction
import json
from guard import HERE,sha,utc
from attached import api,idle,ALIAS
from validation import strict_json
from review_local import fit
def check_trace(result):
    f=json.loads((HERE/"mission.json").read_bytes())["fixtures"]
    if type(result)!=dict or set(result)!={"A","B"}:return {"status":"invalid_structure"}
    for key in ("A","B"):
        row=result[key]
        if type(row)!=list or len(row)!=4 or any(type(n)!=int or not 0<=n<=16 for n in row):return {"status":"invalid_structure"}
    wanted={k:[(p-4*y)**2 for p,y in zip(f["numerators"],f[k],strict=True)] for k in ("A","B")}
    errors={k:[i+1 for i,(l,r) in enumerate(zip(result[k],wanted[k],strict=True)) if l!=r] for k in wanted}
    if any(errors.values()):return {"status":"contradicted","mismatched_fixtures":errors}
    return {"status":"verified","paired_brier":{k:str(Fraction(sum(row),64)) for k,row in result.items()}}
def run():
    _,ident=idle()
    m=[{"role":"user","content":"Forecast p=[1/4,1/4,3/4,3/4]. Actual yA=[0,1,1,1], yB=[1,1,0,1]. For each individual fixture in original order compute the integer 16*(p-y)^2. Return lists A and B. No averaging."}]
    t=api("/apply-template",{"messages":m})["prompt"]
    n=len(api("/tokenize",{"content":t,"add_special":False,"parse_special":True})["tokens"]);fit(n,80,min(ident["context"]))
    arr={"type":"array","items":{"type":"integer"},"minItems":4,"maxItems":4}
    s={"type":"object","properties":{"A":arr,"B":arr},"required":["A","B"],"additionalProperties":False}
    reply=api("/v1/chat/completions",dict(model=ALIAS,messages=m,seed=71,temperature=0,stream=False,cache_prompt=False,max_tokens=80,
        response_format={"type":"json_schema","json_schema":{"name":"residual_trace","strict":True,"schema":s}}),55)
    ch=reply["choices"][0]
    try:value=strict_json(ch["message"]["content"]) if ch["finish_reason"]=="stop" else None
    except ValueError:value=None
    validation=check_trace(value)
    return dict(observed_utc=utc(),experiment="post-discrepancy diagnostic on the same fixtures",pid=ident["pid"],context=ident["context"],
        rendered_tokens=n,usage=reply["usage"],observed=value if validation["status"]!="invalid_structure" else None,**validation)
