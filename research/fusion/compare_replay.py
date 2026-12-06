from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from storage import HERE,write,sha,utc
def run(fresh):
    old=HERE/"observed"
    def get(d,n):return json.loads((d/n).read_bytes())
    a=get(old,"science.json")["engines"];b=get(fresh,"science.json")["engines"]
    rows={k:dict(status_equal=a[k]["status"]==b[k]["status"],values_equal=a[k].get("values")==b[k].get("values"),translation_equal=a[k].get("translation_probe")==b[k].get("translation_probe")) for k in a}
    fa=get(old,"database.json")["probes"];fb=get(fresh,"database.json")["probes"]
    db={k:fa[k]["result"]==fb[k]["result"] for k in ("postgresql","sqlserver","psql","sqlcmd","mcp")}
    fixtures={k:sha(old/k)==sha(fresh/k) for k in ("comparison.csv","exchange.csv","risk.csv","posterior.csv","calibration.csv","distribution.csv","ar_fixture.csv")}
    vendor=get(old,"microsoft-mcp.json")["tools"]==get(fresh,"microsoft-mcp.json")["tools"]
    ok=all(all(v.values()) for v in rows.values()) and all(db.values()) and all(fixtures.values()) and vendor
    return dict(observed_utc=utc(),command="pwsh -NoProfile -File InstrumentCenter.ps1 replay",fresh_run=str(fresh.relative_to(HERE)),passed=ok,
        engine_comparisons=rows,db_fixed_results=db,byte_identical_outputs=fixtures,vendor_tool_schemas_equal=vendor,
        scope="Compare numerical payloads, outcomes and fixed files. Timestamps, performance and live service counters may legitimately vary.")
if __name__=="__main__":
    r=run(Path(sys.argv[1]).resolve());write(Path(sys.argv[2]),r);print(r["passed"]);sys.exit(int(not r["passed"]))
