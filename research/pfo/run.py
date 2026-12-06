"""One foreground operation per invocation, with no scheduler or listener."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ledger import open_db, protocol
from acquire import capture
from performance import report
from workflow import issue, reconcile, verify

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("capture","import","issue","reconcile","cycle","show","verify","export","oracles","gui","gui-smoke"))
    parser.add_argument("--league",choices=("bl1","bl2"))
    parser.add_argument("--input")
    a=parser.parse_args()
    if a.action=="import" and (not a.league or not a.input):parser.error("import needs --league and --input")
    if a.input and a.action!="import" or a.league and a.action not in ("capture","import","cycle"):parser.error("invalid action options")
    write=a.action in ("capture","import","issue","reconcile","cycle")
    from anchors import first,validate,checkpoint
    first()
    with closing(open_db(write=write)) as db:
        if not write:db.execute("BEGIN")
        validate(db)
        if a.action=="import":
            print(capture(db,a.league,a.input));checkpoint(db);return 0
        errors=[]
        if a.action in ("capture","cycle"):
            for league in [a.league] if a.league else protocol()["competitions"]:
                try:print("Capture",league,capture(db,league))
                except (OSError,ValueError) as exc:errors.append(league+": "+str(exc))
        if a.action in ("reconcile","cycle"):print("New outcome revisions",reconcile(db))
        if a.action in ("issue","cycle"):print("New sealed fixture bundles",issue(db))
        if write:
            checkpoint(db)
            for e in errors:print(e,file=sys.stderr)
            return 1 if errors else 0
        integrity=verify(db)
        if a.action=="verify": print(json.dumps(integrity));return 0
        if a.action=="oracles":
            from oracles import audit
            print(json.dumps(audit(db),indent=2));return 0
        view=report(db);view["integrity"]=integrity
        db.rollback()  # Release the read snapshot before an interactive window waits for input.
        if a.action=="export":print(json.dumps(view,ensure_ascii=False));return 0
        if a.action in ("gui","gui-smoke"):
            from desktop import display
            display(view,smoke=a.action=="gui-smoke");return 0
        fields={k:{i:v[i] for i in ("observed_window_ids","due_or_issued","issued","scored","gate_predict","coverage","score_ascertainment","primary")} for k,v in view["cohorts"].items()}
        print(json.dumps(dict(status=view["status"],promoted=view["promoted"],integrity=integrity,cohorts=fields),indent=2))
    return 0
if __name__=="__main__":sys.exit(main())
