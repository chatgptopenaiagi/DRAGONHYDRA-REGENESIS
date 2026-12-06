"""Each invocation has one local driver selection. Only sanitized values reach stdout."""
import json,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import db,db_clients as clients
from catalog import CAT
def run(key):
    if key in ("postgresql","sqlserver"):
        values={op:db.check(key,op,key=="postgresql",routine=False) for op in db.QUERIES}
        role=db.check(key,"version",key=="postgresql",routine=True)
        return dict(status="verified" if all(v["status"]=="verified" for v in values.values()) else "partial",routine_guard=role["status"],**values)
    if key=="psql":return clients.psql()
    if key=="sqlcmd":
        run=subprocess.run([CAT[key]["exe"],"-S","lpc:localhost","-E","-C","-l","4","-t","4","-b","-h","-1","-W","-s","|","-Q","SET NOCOUNT ON; "+db.MATH_SQL],capture_output=True,timeout=10)
        if run.returncode:return {"status":"query_failed","exit":run.returncode}
        return db.safe_result("calibration",run.stdout.decode("ascii").strip().split("|"))
    if key in clients.PG_DRIVERS:
        lib=clients.bind_pg18()
        return dict(clients.driver(key),libpq=lib.PQlibVersion())
    if key in clients.SQL_DRIVERS:return clients.driver(key)
    raise ValueError("unknown probe")
if __name__=="__main__":
    try:output=run(sys.argv[1])
    except Exception as e:output={"status":"adapter_error","category":type(e).__name__}
    print(json.dumps(output));sys.exit(0 if output["status"]=="verified" else 1)
