"""Verify the frozen first prefix and subsequent per-operation local checkpoints."""
import json
from pathlib import Path
from ledger import DB, HERE, canonical, digest

FIRST_ANCHOR_SHA="639490042e21e183b05f667868a119e5c32a80eff766a04df0451d174c6df9fc"
def first():
    b=(HERE/"FIRST-SEAL.json").read_bytes()
    if digest(b)!=FIRST_ANCHOR_SHA:raise ValueError("first-seal manifest changed")
    if not DB.is_file():raise ValueError("authoritative ledger missing; restore the saved local database")
    return json.loads(b)

def validate(db):
    initial=first()
    records=[initial]
    for path in sorted((DB.parent/"anchors").glob("*.json")):
        v=json.loads(path.read_bytes())
        if path.name!=f'{v["seq"]:08d}-{v["head"]}.json':raise ValueError("checkpoint name/content mismatch")
        records.append(v)
    for v in records:
        row=db.execute("SELECT hash FROM events WHERE seq=?",(v["seq"],)).fetchone()
        if row is None or row[0]!=v["head"]:raise ValueError("anchor detects missing or changed history")
    return max(v["seq"] for v in records)

def checkpoint(db):
    # Serialize reads of the committed tip with other foreground writers.
    from ledger import transaction
    with transaction(db):
        last=validate(db)
        row=db.execute("SELECT seq,hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        if row[0]<=last:return
        folder=DB.parent/"anchors";folder.mkdir(exist_ok=True)
        dst=folder/f'{row[0]:08d}-{row[1]}.json'
        data=canonical({"seq":row[0],"head":row[1]})+b"\n"
        # Fully write a sibling first. Windows rename fails if the destination exists.
        import os,tempfile
        with tempfile.NamedTemporaryFile(dir=folder,suffix=".pending",delete=False) as tmp:
            name=Path(tmp.name)
            try:tmp.write(data);tmp.flush();os.fsync(tmp.fileno())
            except BaseException:name.unlink(missing_ok=True);raise
        try:name.rename(dst)
        finally:name.unlink(missing_ok=True)
