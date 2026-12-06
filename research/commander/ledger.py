"""SQLite intent journal and expected-hash, recoverable writes for a single synthetic artifact."""
import hashlib, json, sqlite3, uuid
from contextlib import closing, contextmanager
from guard import HERE, SCRATCH, check, directory, put, utc

def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()

def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else "absent"

def policy(action, instrument):
    return (action, instrument) in {("READ_ONLY", "reference"), ("SAFE_WRITE", "synthetic_receipt")}

class Conflict(RuntimeError):
    pass

class Journal:
    def __init__(self, path=None):
        self.home = directory(check(path or SCRATCH/"commander-ledger", SCRATCH))
        self.target = self.home/"fixture.json"
        self.path = self.home/"history.sqlite3"
        with closing(self.connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS operations (
                    seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, state TEXT NOT NULL,
                    old BLOB, desired BLOB, undo_of INTEGER, created TEXT NOT NULL, finished TEXT);
                CREATE UNIQUE INDEX IF NOT EXISTS single_pending ON operations(state) WHERE state='pending';
                CREATE TABLE IF NOT EXISTS decisions (seq INTEGER PRIMARY KEY, time TEXT, category TEXT, allowed INTEGER);
                CREATE TABLE IF NOT EXISTS missions (id TEXT PRIMARY KEY, definition_hash TEXT, opened TEXT);
                """)
    def connect(self):
        for suffix in ("","-journal","-shm","-wal"):
            check(self.home/("history.sqlite3"+suffix), SCRATCH)
        return sqlite3.connect(self.path, timeout=6, isolation_level=None)
    def contents(self):
        p = check(self.target, SCRATCH)
        if not p.exists(): return None
        if p.stat().st_size > 8192: raise Conflict("artifact exceeds bound")
        return p.read_bytes()
    @contextmanager
    def locked(self):
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise
    def _finish(self, db):
        row = db.execute("SELECT seq,old,desired FROM operations WHERE state='pending'").fetchone()
        if row is None: return
        seq, old, desired = row
        current = self.contents()
        if current == old and current != desired:
            if desired is None:
                check(self.target, SCRATCH).unlink()
            else:
                put(self.target, desired)
        elif current != desired:
            raise Conflict("external edit during pending operation")
        if self.contents() != desired: raise Conflict("post-write verification failed")
        db.execute("UPDATE operations SET state='applied',finished=? WHERE seq=?", (utc(),seq))
    def recover(self):
        with self.locked() as db: self._finish(db)
    def decide(self, category, instrument):
        ok = policy(category, instrument)
        label = category if category in ("READ_ONLY","SAFE_WRITE","PRIVILEGED","NETWORK","DESTRUCTIVE","RELEASE") else "UNKNOWN"
        with self.locked() as db:
            db.execute("INSERT INTO decisions(time,category,allowed) VALUES(?,?,?)",(utc(),label,ok))
        return ok
    def register(self, fingerprint):
        with self.locked() as db:
            db.execute("INSERT OR IGNORE INTO missions VALUES('DHR-CMD-001',?,?)",(fingerprint,utc()))
            if db.execute("SELECT definition_hash FROM missions WHERE id='DHR-CMD-001'").fetchone()!=(fingerprint,):
                raise Conflict("mission definition changed")
    def action(self, mode, expected):
        """Public callers select a registered synthetic stage, never arbitrary file content."""
        stages={"open":encoded({"mission":"DHR-CMD-001","stage":"open"}),
                "verified":encoded({"mission":"DHR-CMD-001","stage":"verified","A":"3/16","B":"7/16"})}
        if mode not in {*stages, "rollback"}: raise ValueError("unregistered stage")
        if not self.decide("SAFE_WRITE","synthetic_receipt"): raise PermissionError
        with self.locked() as db:
            self._finish(db)
            old = self.contents()
            if digest(old) != expected: raise Conflict("stale expected hash")
            undo_of = None
            if mode=="rollback":
                rec=db.execute("SELECT seq,kind,old,desired FROM operations WHERE state='applied' ORDER BY seq DESC LIMIT 1").fetchone()
                if not rec or rec[1]=="rollback" or rec[3]!=old: raise Conflict("no matching single-step rollback")
                undo_of, desired = rec[0], rec[2]
            else: desired = stages[mode]
            if old == desired: return digest(old)
            db.execute("INSERT INTO operations(kind,state,old,desired,undo_of,created) VALUES(?,'pending',?,?,?,?)",(mode,old,desired,undo_of,utc()))
        self.recover()
        return digest(desired)
    def history(self):
        with closing(self.connect()) as db:
            return [dict(seq=n, action=k, state=s, before_sha256=digest(b), after_sha256=digest(a), undo_of=u, utc=t)
                    for n,k,s,b,a,u,t in db.execute("SELECT seq,kind,state,old,desired,undo_of,finished FROM operations ORDER BY seq")]
