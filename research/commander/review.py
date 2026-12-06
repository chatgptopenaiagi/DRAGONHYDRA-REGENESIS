"""Independent review orchestration via installed Copilot CLI, using only Pavel's local provider."""
from pathlib import Path
import json,re,sys,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,SCRATCH,check,directory,sha,write,utc
from children import run
from attached import idle,ALIAS
COPILOT=Path(r"C:\Users\Administrator\AppData\Local\GitHubCopilotCLI\copilot.exe")
def review(decision=False, excerpt=False, provider_defaults=False):
    _,ident=idle()
    w=directory(SCRATCH/("review-"+uuid.uuid4().hex))
    source=check(HERE/"forecast.cpp",HERE).read_text()
    q="Independently review this short C++ implementation on its built-in synthetic examples. Return ONLY JSON with keys verdict (pass or fail), a and b (the actual two numeric output values). Do not use any tools. "+source
    if excerpt:
        lines=[s.strip() for s in source.splitlines() if "double residual =" in s or "sum += residual" in s or "return sum /" in s]
        if len(lines)!=3:raise ValueError("review excerpt no longer matches")
        q="C++ loop: "+" ".join(lines)+" p=.25,.25,.75,.75. yA=0111 yB=1101. Review. Return JSON verdict (pass/fail), a,b (decimal means)."
    cmd=[COPILOT,"--available-tools","--disable-builtin-mcps","--disable-mcp-server","computer-use","--no-custom-instructions","--no-auto-update","--disable-client-telemetry","--no-ask-user","--disallow-temp-dir","--sync-session=off","--no-color","--stream","off","--log-level","error","--model",ALIAS,"-s","-p",q]
    extra=dict(COPILOT_PROVIDER_TYPE="openai",COPILOT_PROVIDER_BASE_URL="http://127.0.0.1:18080/v1",COPILOT_MODEL=ALIAS,COPILOT_PROVIDER_WIRE_API="completions",COPILOT_PROVIDER_MAX_PROMPT_TOKENS=str(max(128,min(ident["context"])-196)),COPILOT_PROVIDER_MAX_OUTPUT_TOKENS="128",COPILOT_MCP_TOOL_CACHE="false",OTEL_SDK_DISABLED="true",HTTP_PROXY="http://127.0.0.1:9",HTTPS_PROXY="http://127.0.0.1:9",NO_PROXY="127.0.0.1,localhost",GIT_CONFIG_GLOBAL="NUL",GIT_CONFIG_NOSYSTEM="1")
    if provider_defaults: extra.pop('COPILOT_PROVIDER_MAX_PROMPT_TOKENS',None)
    if decision:
        extra.update(COPILOT_CLI_ENABLED_FEATURE_FLAGS="DECISIONS_API")
        cmd=cmd[:-2]+["--decision","choice","--choice","A3_B7","--choice","A7_B3","--choice","neither","--output-format","json","-p",
            "Review this C++ program. Choose the integer numerators of A and B using denominator 16, or neither. "+source]
    m,o,e=run(cmd,w,180 if min(ident['context'])>4096 else 100,extra)
    if decision:
        try:
            d=json.loads(o)
        except ValueError:d={}
        choice=None
        def walk(v):
            if isinstance(v,dict):
                for i in v.values():yield from walk(i)
            elif v in ("A3_B7","A7_B3","neither"):yield v
        choices=list(walk(d))
        if m["exit"]==0 and len(set(choices))==1:choice=choices[0]
        return dict(observed_utc=utc(),category="offline_Copilot_CLI_one_shot_decision",selection=choice,
            status="verified" if choice=="A3_B7" else "contradicted" if choice else "unverified",
            resources=m,server=ident,cli=str(COPILOT),binary_sha256=sha(COPILOT),source_sha256=sha(HERE/"forecast.cpp"),
            diagnostics=[c for c in ("context","offline","not supported","model","provider","unauthorized","unsupported","404","401","argument","decision","authentication","connection","api key") if c in (o+e).lower()],
            output_shape=list(d)[:10] if isinstance(d,dict) else type(d).__name__)
    from validation import strict_json
    v=None
    candidate=o.strip()
    fenced=re.fullmatch(r"```(?:json)?\s*(\{[^{}]+\})\s*```",candidate,re.IGNORECASE)
    try:
        d=strict_json(fenced[1] if fenced else candidate)
        if isinstance(d,dict) and set(d)=={"verdict","a","b"} and d["verdict"] in ("pass","fail") and all(type(d[k]) in (int,float) and abs(d[k])<=1 for k in ("a","b")):v=d
    except (ValueError,TypeError):pass
    status="verified" if m["exit"]==0 and v=={"verdict":"pass","a":.1875,"b":.4375} else "contradicted" if v else "unverified"
    cats=[x for x in ("context","too long","too large","maximum","authentication","unknown option","model not found","configuration","offline","not trusted","provider","invalid","timeout","400","403","404") if x in (o+e).lower()]
    detail=[]
    for line in (e+"\n"+o).splitlines():
        if len(line)<500 and re.search(r"(?i)context|token limit|prompt length",line):
            # Synthetic review, clean environment. Keep only the token-window terms and numbers.
            words=re.findall(r"(?i)\b(?:context|minimum|required|window|token[s]?|input|output|limit|at|least|exceeds|available|size|small|maximum|length|reserved|budget|too|model|for|needs|support|supported|larger|less|than|[0-9][0-9,.]*)\b",line)
            if words:detail.append(" ".join(words)[:250])
    return dict(observed_utc=utc(),safe_context_diagnostics=detail[:4],client_prompt_budget='provider default' if provider_defaults else extra['COPILOT_PROVIDER_MAX_PROMPT_TOKENS'],status=status,review=v,scope="three verbatim arithmetic lines and both synthetic fixtures" if excerpt else "full C++ source",source_sha256=sha(HERE/"forecast.cpp"),cli=str(COPILOT),binary_sha256=sha(COPILOT),provider=ALIAS,endpoint="http://127.0.0.1:18080/v1",server_identity=ident,resources=m,categories=cats,
        independence="Separate Copilot CLI review invocation; local model weights shared with Qwen. No cloud model, GitHub credential or tool permission supplied.")
if __name__=="__main__":
    r=review();write(SCRATCH/"latest-probes/copilot-review.json",r);print(r["status"],r["review"],r["resources"]["exit"],r["categories"])
