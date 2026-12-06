from pathlib import Path
import json,sys,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,ROOT,SCRATCH,directory,check,write,utc
def perform(kind):
    from state import record
    if kind=="experiment":
        from integration import experiment
        r=experiment();p=Path(r["ledger_path"]).parent.parent/"receipt.json"
    elif kind in ("live","mcp","gaussian"):
        dest=directory(SCRATCH/("run-"+uuid.uuid4().hex))
        if kind=="gaussian":
            from gaussian_bridge import run
            r=run()
        elif kind=="mcp":
            from interop import run
            r=run()
        else:
            from attached import trial,identity
            from planner import plan
            from tools_probe import route
            from review_local import run
            _,ident=identity()
            routing=[plan(k,True,min(ident["context"])) for k in ("association","spread","implementation","code_review")]
            probes=[trial(k) for k in ("descriptive","brier")]
            routes=[route(k) for k in ("association","spread")]
            review=run()
            passed=all(row["status"]=="verified" for row in probes+routes)
            r=dict(observed_utc=utc(),status="verified" if passed else "failed",scope="Fixed mathematical probes and registered tool selection",
                   probes=probes,proposals=routes,routing=routing,code_review=review,
                   review_accepted=review["status"]=="verified",engineering_decision="Require independent compile and exact reference before acceptance")
        p=dest/"receipt.json";write(p,r)
    else:raise ValueError("unregistered action")
    record(p,kind,r["status"]);return r,p
def main(action):
    if action in ("experiment","live","mcp","gaussian"):
        r,p=perform(action);print(json.dumps({"status":r["status"],"receipt":str(p),"review_outcome":r.get("code_review",{}).get("status")}))
        return int(r["status"]!="verified")
    if action in ("gui","gui-smoke"):
        from console import show
        r=show(action=="gui-smoke")
        if r:print(json.dumps(r))
        return 0
    if action=="gaussian-offline":
        from gaussian import calculate
        r=calculate()
        print(json.dumps(r))
        return int(r["analytic_status"]!="verified" or r["simulation_status"]!="within_preregistered_bounds")
    if action=="verify":
        from preserve import verify
        print(json.dumps(verify()));return 0
    if action=="test":
        import unittest
        tests=unittest.defaultTestLoader.discover(str(HERE),pattern="test_*.py")
        return int(not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful())
    if action=="status":
        print((HERE/"CAPABILITY-REGISTRY.json").read_text(encoding="utf-8"));return 0
    if action=="prior-tests":
        from regression import run
        return run()
    if action=="copilot":
        from review import review
        from attached import identity
        _,ident=identity()
        r=review(excerpt=min(ident["context"])<=4096,provider_defaults=True);dest=directory(SCRATCH/("review-receipt-"+uuid.uuid4().hex))/"receipt.json";write(dest,r)
        print(json.dumps({"status":r["status"],"receipt":str(dest)}));return int(r["status"]!="verified")
    raise ValueError("unregistered action")
if __name__=="__main__":sys.exit(main(sys.argv[1] if len(sys.argv)>1 else "gui"))
