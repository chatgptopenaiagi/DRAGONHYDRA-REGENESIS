"""Local append-only evidence and receipt chain. All production clocks are sampled here."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
DB = HERE / "live" / "observatory.sqlite3"
PROTOCOL_HASH = "afbd9fa8d29a37cce6b96483150c7b3ba78762edb9256b39df415a7f7e19be4b"
GENESIS = "0" * 64

def digest(data):
    return sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()

def clock():
    return datetime.now(timezone.utc)

def stamp(t):
    if t.utcoffset() is None:
        raise ValueError("timezone required")
    return t.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")

def instant(s):
    if not isinstance(s, str):
        raise ValueError("explicit UTC offset required")
    t = datetime.fromisoformat(s)
    if t.utcoffset() is None:
        raise ValueError("explicit UTC offset required")
    return t.astimezone(timezone.utc)

def protocol():
    b = (HERE / "protocol.json").read_bytes()
    if digest(b) != PROTOCOL_HASH:
        raise ValueError("preregistration fingerprint changed")
    return json.loads(b)

def open_db(path=DB, write=False):
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(path, isolation_level=None, timeout=8)
        db.execute("PRAGMA recursive_triggers=ON")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS blobs (hash TEXT PRIMARY KEY, body BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, ident TEXT NOT NULL,
            at TEXT NOT NULL, previous TEXT NOT NULL, payload BLOB NOT NULL, hash TEXT NOT NULL UNIQUE,
            UNIQUE(kind,ident));
        """)
        for table in ("events", "blobs"):
            for action in ("UPDATE", "DELETE"):
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS protect_{table}_{action} BEFORE {action}
                   ON {table} BEGIN SELECT RAISE(ABORT,'append-only'); END""")
    else:
        db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, isolation_level=None)
        db.execute("PRAGMA query_only=ON")
    db.row_factory = sqlite3.Row
    return db

@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise

def events(db, kind=None):
    rows = db.execute("SELECT * FROM events ORDER BY seq" if kind is None else
                      "SELECT * FROM events WHERE kind=? ORDER BY seq", () if kind is None else (kind,))
    return [dict(dict(row), payload=json.loads(row["payload"])) for row in rows]

def envelope(seq, kind, ident, at, previous, payload):
    return digest(canonical([seq, kind, ident, at, previous, payload]))

def append(db, kind, ident, payload, at):
    if not db.in_transaction:
        raise RuntimeError("event requires atomic transaction")
    last = db.execute("SELECT seq,at,hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
    seq, prev = (last["seq"]+1,last["hash"]) if last else (1,GENESIS)
    at = stamp(at)
    if last and at < last["at"]:
        raise ValueError("local clock moved backwards")
    h = envelope(seq,kind,ident,at,prev,payload)
    db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?)",(seq,kind,ident,at,prev,canonical(payload),h))
    return h

def raw(db, h):
    row=db.execute("SELECT body FROM blobs WHERE hash=?",(h,)).fetchone()
    if row is None or digest(row[0]) != h:
        raise ValueError("source body missing or changed")
    return row[0]

def verify_chain(db, anchor=None):
    prev=GENESIS
    rows=events(db)
    for i,r in enumerate(rows,1):
        if r["seq"]!=i or r["previous"]!=prev or (i>1 and r["at"]<rows[i-2]["at"]):
            raise ValueError("event ordering or link changed")
        prev=envelope(i,r["kind"],r["ident"],r["at"],prev,r["payload"])
        if r["hash"]!=prev:
            raise ValueError("event fingerprint differs")
        if r["kind"]=="capture":
            raw(db,r["payload"]["sha256"])
    if anchor and (len(rows)<anchor["seq"] or rows[anchor["seq"]-1]["hash"]!=anchor["head"]):
        raise ValueError("anchored prefix missing or changed")
    return {"seq":len(rows),"head":prev}

def anchor():
    p=HERE/"FIRST-SEAL.json"
    return json.loads(p.read_bytes()) if p.exists() else None
