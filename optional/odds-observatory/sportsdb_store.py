"""Only external evidence is written. One immutable SQL row preserves a capture and its exact bytes."""
import base64
from contextlib import closing
import json
from pathlib import Path
import sys
from sportsdb_capture import read_capture, packed, digest, BASE

def connect(engine):
    sys.path.insert(0,str(Path(__file__).with_name("historical")))
    from sqlstore import Pg,Ms
    if engine=="pg":return Pg()
    if engine=="ms":return Ms()
    raise ValueError("Unknown database")

def mirror(engine,h,meta,raw):
    pg=engine=="pg";table=("public" if pg else "dbo")+".external_api_captures"
    at=lambda n:"$"+str(n) if pg else "?"
    ts="timestamptz" if pg else "datetimeoffset(6)"
    doc=packed(meta);payload=base64.b64encode(raw or b"").decode("ascii")
    with closing(connect(engine)) as db:
        db.run("BEGIN" if pg else "BEGIN TRANSACTION")
        try:
            if pg:
                db.run("SET LOCAL lock_timeout='6s'");db.run("SET LOCAL statement_timeout='15s'")
                db.run("SELECT pg_advisory_xact_lock(67331594)")
                exists=int(db.run("SELECT COUNT(*) FROM pg_tables WHERE schemaname='public' AND tablename='external_api_captures'")[0][0])
            else:
                db.run("SET LOCK_TIMEOUT 6000")
                db.run("DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource='DHR_EXTERNAL_CAPTURES',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=6000; IF @r<0 THROW 51000,'Evidence writer busy',1")
                exists=int(db.run("SELECT COUNT(*) FROM sys.tables WHERE object_id=OBJECT_ID('dbo.external_api_captures')")[0][0])
            if not exists:
                blob="text" if pg else "varchar(max)"
                db.run(f"CREATE TABLE {table}(receipt_sha256 char(64) PRIMARY KEY, source varchar(24) NOT NULL, tier varchar(2) NOT NULL, entity_type varchar(40) NOT NULL, remaining_quota int NULL, source_url varchar(1400) NOT NULL, acquired_utc {ts} NOT NULL, evidence_cutoff_utc {ts} NOT NULL, raw_sha256 char(64) NOT NULL, receipt_json {blob} NOT NULL, raw_base64 {blob} NOT NULL)"+("" if pg else " WITH (LEDGER=ON (APPEND_ONLY=ON))"))
                if pg:
                    db.run("CREATE FUNCTION public.dhr_preserve_external_capture() RETURNS trigger LANGUAGE plpgsql AS 'BEGIN RAISE EXCEPTION ''external_api_captures is append-only''; END'")
                    db.run(f"CREATE TRIGGER dhr_preserve_external_capture BEFORE UPDATE OR DELETE OR TRUNCATE ON {table} FOR EACH STATEMENT EXECUTE FUNCTION public.dhr_preserve_external_capture()")
            guard=db.run("SELECT COUNT(*) FROM pg_trigger WHERE tgrelid='public.external_api_captures'::regclass AND tgname='dhr_preserve_external_capture' AND tgenabled IN ('O','A') AND (tgtype & 58)=58" if pg else "SELECT COUNT(*) FROM sys.tables WHERE object_id=OBJECT_ID('dbo.external_api_captures') AND ledger_type=3")
            if int(guard[0][0])!=1:raise RuntimeError("Missing append-only protection")
            already=int(db.run(f"SELECT COUNT(*) FROM {table} WHERE receipt_sha256="+at(1),[h])[0][0])
            args=[h,meta["source"],meta["tier"],meta["url"],meta["acquired_utc"],meta["evidence_cutoff_utc"],meta["raw_sha256"],doc,payload]
            if not already:
                db.run(f"INSERT INTO {table}(receipt_sha256,source,tier,source_url,acquired_utc,evidence_cutoff_utc,raw_sha256,receipt_json,raw_base64,entity_type,remaining_quota) VALUES("+",".join(f"CAST({at(i)} AS {ts})" if i in (5,6) else at(i) for i in range(1,11))+f",NULLIF(CAST({at(11)} AS int),-1))",args+[meta["entity_type"],meta["remaining"] if meta["remaining"] is not None else -1])
            rows=db.run(f"SELECT receipt_json,raw_base64,entity_type,remaining_quota FROM {table} WHERE receipt_sha256={at(1)} AND source={at(2)} AND tier={at(3)} AND source_url={at(4)} AND acquired_utc=CAST({at(5)} AS {ts}) AND evidence_cutoff_utc=CAST({at(6)} AS {ts}) AND raw_sha256={at(7)}",args[:7])
            if len(rows)!=1:raise RuntimeError("Capture read-back differs")
            text,b64,entity,remaining=rows[0]
            if (digest(text.encode("ascii"))!=h or base64.b64decode(b64,validate=True)!=(raw or b"") or entity!=meta["entity_type"]
                    or (int(remaining) if remaining is not None else None)!=meta["remaining"]):raise RuntimeError("Capture read-back differs")
            count=int(db.run(f"SELECT COUNT(*) FROM {table}")[0][0])
            db.run("COMMIT");return {"receipt_sha256":h,"rows":count,"inserted":not already,"raw_sha256":meta["raw_sha256"]}
        except BaseException:
            db.run("ROLLBACK");raise

def reviewable_failure(meta,raw):
    return (raw is None and meta.get("source")=="sportmonks" and not meta.get("raw_retained")
            and meta.get("imported")==0 and meta.get("status") in ("access_forbidden","rate_limited")
            and isinstance(meta.get("raw_sha256"),str) and len(meta["raw_sha256"])==64)

def append(h,confirmation,base=BASE,write=mirror):
    if confirmation!="append/"+h:raise ValueError("Receipt-specific confirmation required")
    meta,raw=read_capture(h,base)
    if not ((meta["status"]=="captured" and raw is not None) or reviewable_failure(meta,raw)):
        raise ValueError("This capture has no reviewable evidence")
    out={}
    for e in ("pg","ms"):
        try:out[e]=write(e,h,meta,raw)
        except Exception as exc:out[e]={"status":"unavailable or read-back failed","error_type":type(exc).__name__}
    return out
