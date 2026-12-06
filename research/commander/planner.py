"""Choose roles only for registered engineering missions; use measured context and verification status."""
from guard import HERE,sha
import json,re
def plan(intent,local_available,context):
    if intent not in ("association","spread","implementation","code_review"):raise ValueError("unregistered intent")
    if type(local_available)!=bool or type(context)!=int or context<0:raise ValueError("invalid capability metadata")
    selected={"intent":intent,"engineering_owner":"current Codex chat","can_execute_model_output":False}
    if intent=="implementation":
        return dict(selected,reason="Primary engineering task",engine="current Codex chat",acceptance=["compile","exact reference","regression tests"])
    if intent=="code_review":
        previous=json.loads((HERE/"observed/copilot-review.json").read_bytes())
        observed_limit=min(previous["server_identity"]["context"])
        larger=HERE/"observed/copilot-provider-default.json"
        if larger.is_file():
            extra=json.loads(larger.read_bytes())
            if extra["status"]!="verified":
                observed_limit=max(observed_limit,min(extra["server_identity"]["context"]))
                match=re.search(r"(\d+) tokens exceeds", " ".join(extra.get("safe_context_diagnostics",[])))
                if match:observed_limit=max(observed_limit,int(match[1])+128+32-1)
        if not local_available:return dict(selected,engine="exact reference and compiler",external_review="unavailable")
        if context<=observed_limit and previous["status"]!="verified":
            return dict(selected,engine="compact local source review",external_review="full Copilot review exceeded measured context",
                        acceptance=["compare claimed outputs with compiled results","classify discrepancy"])
        return dict(selected,engine="optional Copilot CLI",external_review="requires explicit bounded review and a valid response")
    return dict(selected,engine="Qwen fixed-schema proposal" if local_available else "exact local reference",
                acceptance=["registered task/tool match","independent exact result"])
