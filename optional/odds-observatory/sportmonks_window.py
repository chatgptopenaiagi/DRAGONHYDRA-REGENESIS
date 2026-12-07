"""One operator-authorized Liverpool page. MCP callers cannot supply a key or consent flag."""
import json
from pathlib import Path
import sqlite3
import subprocess

from common import HERE, ROOT, check, events, ledger
from sportmonks_evidence import BASE, collect, route, remaining_wait, plans, normalize
from sportmonks_prices import board
from sportsdb_capture import digest, journal, packed, read_capture
from sportsdb_http import utc

TARGET = "DragonHydraRegenesis/ProviderCenter/v1/credential/sportmonks"


def authorize(url):
    exe=check(HERE/"bin/Release/net10.0-windows/DragonHydra.OddsObservatory.exe", ROOT)
    try:
        proc=subprocess.run([str(exe),"--sportmonks-consent",url], stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=100)
        return proc.returncode==0
    except (OSError,subprocess.TimeoutExpired):
        return False


def credential():
    import win32cred, pywintypes
    try:
        entry=win32cred.CredRead(TARGET,win32cred.CRED_TYPE_GENERIC)
    except pywintypes.error as exc:
        if exc.winerror==1168:return None
        raise
    blob=entry["CredentialBlob"]
    return blob.decode("ascii") if isinstance(blob,bytes) else None


def forecasts():
    with ledger() as (db,_):
        return events(db,"forecast")


def display(meta,receipt):
    try:
        local=forecasts()
    except (OSError,ValueError,RuntimeError, sqlite3.Error):
        data=board(meta,receipt,[])
        for row in data["rows"]:row["comparison"]={"status":"Local ledger unavailable for comparison."}
        return data
    return board(meta,receipt,local)


def cooldown(base):
    if not check(base/"evidence.sqlite3",ROOT).exists():return None
    with journal(base,readonly=True) as db:return remaining_wait(db,"Fixture",utc())


def request_page(start,categories,days=14,page=1,*,base=BASE,ask=authorize,key_from_vault=credential,capture=collect):
    opts={"start":start,"days":days,"page":page,"categories":categories}
    url=route("team-window",opts)
    wait=cooldown(base)
    if wait:return {"status":"cooldown","entity":"Fixture","wait_until":wait}
    if not ask(url):return {"status":"declined"}
    try:
        secret=key_from_vault()
    except Exception:
        return {"status":"credential_unavailable"}
    if not secret:return {"status":"missing_key"}
    result=capture("team-window",opts,secret,True,base)
    if "receipt" not in result:return result
    return display(result,result["receipt"])


def latest(base=BASE):
    if not check(base/"evidence.sqlite3",ROOT).exists():return {"status":"no_capture"}
    with journal(base,readonly=True) as db:
        row=db.execute("SELECT receipt FROM captures WHERE json_extract(meta,'$.operation')='team-window' AND status='captured' ORDER BY seq DESC LIMIT 1").fetchone()
    if not row:return {"status":"no_capture"}
    meta,raw=read_capture(row["receipt"],base)
    if raw is None:raise ValueError("Missing original payload")
    return display(meta,row["receipt"])


def sample():
    path=check(HERE/"fixtures/sportmonks-liverpool-simulated.json",ROOT)
    raw=path.read_bytes()
    obj=json.loads(raw)
    opts={"start":"2040-01-03","days":14,"page":1,"categories":["participants","scores","odds","predictions","xg"]}
    valid,held=normalize(obj,"team-window",opts)
    meta={"schema":"dhr.sportmonks.simulation.v1","source_mode":"Synthetic demonstration",
          "status":"captured","url":route("team-window",opts),"raw_sha256":digest(raw),
          "acquired_utc":"2040-01-02T12:00:00+00:00","observed_plans":plans(obj),
          "categories":opts["categories"],"reported_entity":obj["rate_limit"]["requested_entity"],"remaining":obj["rate_limit"]["remaining"],
          "resets_in_seconds":obj["rate_limit"]["resets_in_seconds"],"held":held,
          "decisions":[{"observation":r} for r in valid]}
    return display(meta,digest(packed(meta).encode()))
