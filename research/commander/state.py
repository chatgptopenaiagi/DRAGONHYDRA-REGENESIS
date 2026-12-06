from contextlib import closing
from pathlib import Path
import json,sqlite3
from guard import HERE, SCRATCH, check, directory, sha, utc
def connection():
    home=directory(HERE/"state")
    for suffix in ("","-journal","-wal","-shm"):
        check(home/("missions.sqlite3"+suffix),HERE)
    db=sqlite3.connect(home/"missions.sqlite3",timeout=8)
    db.execute("""CREATE TABLE IF NOT EXISTS runs
        (path TEXT PRIMARY KEY, sha256 TEXT NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL, completed_utc TEXT NOT NULL)""")
    return db
def record(receipt, kind,status):
    if kind not in {"experiment","live","mcp","gaussian"} or status not in {"verified","failed","unverified","partial"}: raise ValueError("unregistered receipt")
    receipt=check(Path(receipt),SCRATCH)
    with closing(connection()) as db,db:
        db.execute("INSERT OR IGNORE INTO runs VALUES (?,?,?,?,?)",(str(receipt),sha(receipt),kind,status,utc()))
        if db.execute("SELECT sha256 FROM runs WHERE path=?",(str(receipt),)).fetchone()!=(sha(receipt),):
            raise ValueError("recorded receipt changed")
def recent():
    p=check(HERE/"state/missions.sqlite3", HERE)
    if not p.exists():return []
    with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)) as db:
        return db.execute("SELECT completed_utc,kind,status,sha256 FROM runs ORDER BY rowid DESC LIMIT 20").fetchall()
