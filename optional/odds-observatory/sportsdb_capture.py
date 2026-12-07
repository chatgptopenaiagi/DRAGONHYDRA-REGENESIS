"""Private, append-only observation log. The scientific ledger never reads this module."""
import base64
from collections import Counter
from contextlib import closing,contextmanager
from datetime import datetime
import hashlib
import http.client
import json
from pathlib import Path
import sqlite3
import ssl
import uuid
from common import STATE,ROOT,check,mkdir,fixed_hash
from sportsdb_http import destination,request,utc,stamp,expiry,classify,RATE_MESSAGE
from sportsdb_normalize import parse,references,match,simplify

BASE=STATE/"sportsdb"
def packed(v):return json.dumps(v,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":"))
def digest(b):return hashlib.sha256(b).hexdigest()

@contextmanager
def journal(base=BASE,readonly=False):
    if not readonly:mkdir(base)
    path=check(base/"evidence.sqlite3",ROOT)
    for suffix in ("-wal","-shm","-journal"):check(Path(str(path)+suffix),ROOT)
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro' if readonly else path,uri=readonly,timeout=2,isolation_level=None)) as db:
        db.row_factory=sqlite3.Row
        if not readonly and not db.execute("SELECT 1 FROM sqlite_master WHERE name='captures'").fetchone():
            db.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS captures(seq INTEGER PRIMARY KEY, receipt TEXT UNIQUE NOT NULL, tier TEXT NOT NULL, status TEXT NOT NULL, acquired TEXT NOT NULL, wait_until TEXT, meta TEXT NOT NULL, raw BLOB);
            CREATE TABLE IF NOT EXISTS observations(seq INTEGER PRIMARY KEY, capture TEXT NOT NULL, entity TEXT NOT NULL, fingerprint TEXT NOT NULL, data TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS obs_entity ON observations(entity,seq);
            CREATE TRIGGER IF NOT EXISTS keep_capture BEFORE UPDATE ON captures BEGIN SELECT RAISE(ABORT,'append only'); END;
            CREATE TRIGGER IF NOT EXISTS keep_capture_delete BEFORE DELETE ON captures BEGIN SELECT RAISE(ABORT,'append only'); END;
            CREATE TRIGGER IF NOT EXISTS keep_obs BEFORE UPDATE ON observations BEGIN SELECT RAISE(ABORT,'append only'); END;
            CREATE TRIGGER IF NOT EXISTS keep_obs_delete BEFORE DELETE ON observations BEGIN SELECT RAISE(ABORT,'append only'); END;
            COMMIT;
            """)
        yield db

def lockout(db,now):
    row=db.execute("SELECT wait_until,tier,status FROM captures WHERE wait_until>? ORDER BY wait_until DESC LIMIT 1",(stamp(now),)).fetchone()
    if row:return dict(row)

def sensitive(obj,key):
    if isinstance(obj,dict):return any(sensitive(k,key) or sensitive(v,key) for k,v in obj.items())
    if isinstance(obj,list):return any(sensitive(v,key) for v in obj)
    return isinstance(obj,str) and (bool(key and key in obj) or "api_token=" in obj.casefold())

def store_event(db,meta,body,new):
    encoded=packed(meta);h=digest(encoded.encode())
    db.execute("INSERT INTO captures(receipt,tier,status,acquired,wait_until,meta,raw) VALUES(?,?,?,?,?,?,?)",(h,meta["tier"],meta["status"],meta["acquired_utc"],meta["wait_until"],encoded,body))
    db.executemany("INSERT INTO observations(capture,entity,fingerprint,data) VALUES(?,?,?,?)",[(h,*r) for r in new])
    db.commit()
    return {"receipt":h,**meta}

def decisions(db,items,refs):
    sealed,history=refs(items);result=[];new=[]
    for item in items:
        entity=item["kind"]+"/"+item["id"];fp=digest(packed(item).encode())
        ref=None;reason=None
        if item["kind"]=="event":
            reason,ref=match(item,sealed,history)
            if reason is None:
                # A changed provider ID can describe an already captured fixture.
                alias=db.execute("""SELECT entity FROM observations WHERE json_extract(data,'$.day')=?
                    AND json_extract(data,'$.home')=? COLLATE NOCASE AND json_extract(data,'$.away')=? COLLATE NOCASE
                    AND entity<>? LIMIT 1""",(item["day"],item["home"],item["away"],entity)).fetchone()
                if alias:reason,ref="possible external alias",alias["entity"]
        prior=db.execute("SELECT fingerprint,capture FROM observations WHERE entity=? ORDER BY seq DESC LIMIT 1",(entity,)).fetchone()
        if reason in (None,"historical revision"):
            if prior and prior["fingerprint"]==fp:reason,ref="unchanged",prior["capture"]
            else:
                reason=reason or ("updated" if prior else "new")
                new.append((entity,fp,packed(item)))
        result.append(dict(entity=entity,action=reason,reference=ref,observation=item))
    return result,new

def capture(tier,op,q,key=None,confirmed=False,base=BASE,wire=request,clock=utc,refs=references):
    url=destination(tier,op,q);q=q.strip()
    if tier=="V2" and (not key or not confirmed):return {"status":"confirmation_required" if key else "missing_key"}
    if tier=="V1" and key is not None:raise ValueError("V1 uses its public account")
    if key is not None and (not isinstance(key,str) or not key.isascii() or not all(33<=ord(c)<=126 for c in key) or len(key)>512 or key in url):
        return {"status":"unusable_credential"}
    with journal(base) as db:
        db.execute("BEGIN IMMEDIATE") # Serialize the cooldown test and the single request across open windows.
        started=clock();blocked=lockout(db,started)
        if blocked:return {"status":"cooldown","cooldown":blocked}
        code=None;headers={};body=None;complete=False
        try:code,headers,body,complete=wire(url,key)
        except ssl.SSLError:status="tls_failure"
        except (OSError,http.client.HTTPException):status="network_unavailable"
        else:status=classify(code,headers,body,complete)
        observed=clock();acquired=stamp(observed)
        limited=status=="rate_limited"
        zero=any(headers.get(k)=="0" for k in ("x-ratelimit-remaining","ratelimit-remaining"))
        wait,declared=expiry(headers,observed) if limited or zero or (code==503 and "retry-after" in headers) else (None,None)
        rejected={};rows=[];new=[];retain=False
        if status=="captured":
            try:
                # Do not persist a provider response that echoes the operator's key, including JSON escapes.
                if key and (key.encode() in body or sensitive(json.loads(body),key)):
                    status="credential_echo_withheld"
                else:
                    items,rejected=parse(body,tier,op,q,observed)
                    retain=True
                    try:rows,new=decisions(db,items,refs)
                    except (OSError,ValueError,RuntimeError,sqlite3.Error,KeyError):
                        status="reference_unavailable";rejected["protected reference unavailable"]=len(items)
            except (TypeError,ValueError,UnicodeError,RecursionError):status="invalid_payload"
        meta={"schema":"dhr.sportsdb.capture.v1","event_id":uuid.uuid4().hex,"source":"TheSportsDB","tier":tier,"operation":op,
              "entity_type":"team" if op.startswith("team") else "fixture","source_mode":"provider response","url":url,"requested_utc":stamp(started),"acquired_utc":acquired,"evidence_cutoff_utc":acquired,"source_published_utc":None,
              "http_status":code,"status":status,"raw_sha256":digest(body) if body is not None and complete else None,
              "partial_sha256":digest(body) if body is not None and not complete else None,"body_bytes_read":len(body) if body is not None else None,
              "raw_retained":retain,"retry_after":declared,"wait_until":wait,"remaining":next((int(headers[k]) for k in ("x-ratelimit-remaining","ratelimit-remaining") if k in headers and headers[k].isascii() and headers[k].isdigit() and len(headers[k])<=9),None),
              "imported":len(new),"held":rejected,"decisions":rows}
        return store_event(db,meta,body if retain else None,new)

def snapshot(base=BASE,clock=utc,offset=0):
    if type(offset)!=int or not 0<=offset<=100000000:raise ValueError("Invalid page")
    if not check(base/'evidence.sqlite3',ROOT).exists():return dict(events=[],rows=[],offset=offset,total_rows=0,cooldown=None,last_success=None,recent_rate_limits=0,recent_count=0)
    with journal(base,readonly=True) as db:
        logs=[{"receipt":r["receipt"],**{k:v for k,v in json.loads(r["meta"]).items() if k!="decisions"}} for r in db.execute("SELECT receipt,meta FROM captures ORDER BY seq DESC LIMIT 20")]
        rows=[{"receipt":r["capture"],"acquired_utc":r["acquired"],"source":json.loads(r["meta"])["source"],"source_url":json.loads(r["meta"])["url"],**json.loads(r["data"])} for r in db.execute("""SELECT o.data,o.capture,c.acquired,c.meta FROM observations o JOIN captures c ON c.receipt=o.capture ORDER BY o.seq DESC LIMIT 25 OFFSET ?""",(offset,))]
        last=db.execute("SELECT acquired FROM captures WHERE status='captured' ORDER BY seq DESC LIMIT 1").fetchone()
        return {"events":logs,"rows":rows,"offset":offset,"total_rows":db.execute("SELECT COUNT(*) FROM observations").fetchone()[0],
                "cooldown":lockout(db,clock()),"last_success":last[0] if last else None,"recent_rate_limits":sum(r["status"]=="rate_limited" for r in logs),"recent_count":len(logs)}
def read_capture(h,base=BASE):
    with journal(base,readonly=True) as db:
        r=db.execute("SELECT meta,raw FROM captures WHERE receipt=?",(fixed_hash(h),)).fetchone()
        if not r or digest(r["meta"].encode())!=h:raise ValueError("Invalid capture receipt")
        m=json.loads(r["meta"])
        if r["raw"] is not None and digest(r["raw"])!=m["raw_sha256"]:raise ValueError("Payload hash mismatch")
        return m,r["raw"]
