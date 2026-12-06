"""Operator entry point; verify actual storage paths before starting a historical writer."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from sqlstore import Pg,Ms,closing,name
from stage import BASE,ROOT,check,dump
from importer import run
from reader import install

def preflight():
    existing={}
    for pg,kind in [(True,"pg"),(False,"ms")]:
        with closing(Pg() if pg else Ms()) as db:
            paths=db.run("SELECT current_setting('data_directory') UNION SELECT pg_tablespace_location(oid) FROM pg_tablespace WHERE pg_tablespace_location(oid)<>''" if pg else "SELECT physical_name FROM sys.master_files WHERE database_id IN (DB_ID(),DB_ID('tempdb'))")
            if not paths:raise ValueError("Database storage destinations unverified")
            for (p,) in paths:check(Path(p))
            existing[kind]=[p for p, in paths]
    return existing
def main(deep=False):
    paths=preflight();ptr=check(BASE/"active.json",ROOT)
    if ptr.exists():
        last=json.loads(ptr.read_bytes())
        for pg,kind in [(True,"pg"),(False,"ms")]:
            with closing(Pg() if pg else Ms()) as db:
                ready=db.run("SELECT digest,rows_total FROM "+name("ready",pg)+" WHERE edition="+("$1" if pg else "?"),[last["edition"]])
                expected=last["stores"][kind]
                if not ready or ready[0][0]!=expected["sha256"] or int(ready[0][1])!=sum(expected["counts"].values()):deep=True
    receipt=run(deep)
    install()
    return receipt
if __name__=="__main__":print(dump(main("--deep" in sys.argv)))
