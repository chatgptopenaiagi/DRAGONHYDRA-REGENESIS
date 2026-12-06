from pathlib import Path
import sys,sqlite3,json,os,tempfile,shutil
from contextlib import closing
sys.path.insert(0,str(Path(__file__).parent))
from stage import BASE,ROOT,prepare,dump,sha,check,mkdir,utc,save
from analysis import build_views
from sqlstore import sync

def run(deep=False):
    mkdir(BASE)
    with closing(sqlite3.connect(check(BASE/"writer.sqlite3",ROOT),timeout=1)) as lock:
        lock.execute("BEGIN IMMEDIATE")
        path=prepare()
        impl=sha(b"".join((Path(__file__).parent/n).read_bytes() for n in ("analysis.py","sqlstore.py","importer.py")))
        edition=sha((path.parent.name+impl).encode())
        marker=check(BASE/"active.json",ROOT)
        if marker.exists() and not deep:
            old=json.loads(marker.read_bytes())
            if old["edition"]==edition:return {"status":"Already imported","edition":edition,"matches":old["inventory"]["unique_matches"]}
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA temp_store=MEMORY")
            db.execute("CREATE INDEX IF NOT EXISTS by_source ON obs(sid,line)")
            db.execute("DELETE FROM views WHERE id<>'inventory'")
            research=build_views(db)
            inventory=json.loads(db.execute("select doc from views where id='inventory'").fetchone()[0])
        print("Verified projections; publishing",edition,flush=True,file=sys.stderr)
        results={engine:sync(path,edition,engine) for engine in ("pg","ms")}
        if results["pg"]["sha256"]!=results["ms"]["sha256"]:raise ValueError("Database fingerprints disagree")
        rec=dict(edition=edition,stage=path.parent.name,checked=utc(),stores=results,inventory={k:v for k,v in inventory.items() if k!="files"},research=research)
        save(path.parent/"publication.json",dump(rec).encode());save(marker,dump(rec).encode())
        return {"status":"Verified in PostgreSQL and SQL Server","edition":edition,"matches":inventory["unique_matches"]}
if __name__=="__main__":print(dump(run("--deep" in sys.argv)))
