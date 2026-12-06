"""Explicit bounded, credential-free OpenLigaDB reads and separate manual shadow captures."""
import json
from pathlib import Path
import urllib.request
from ledger import append, clock, digest, events, protocol, stamp, transaction, verify_chain, anchor

MAX_BYTES=6*1024*1024
class RefuseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def source_url(league):
    p=protocol()
    if league not in p["competitions"]:
        raise ValueError("competition outside protocol")
    return p["source"].format(league=league)

def bounded_read(stream):
    data=stream.read(MAX_BYTES+1)
    if not data or len(data)>MAX_BYTES:
        raise ValueError("source size outside bound")
    return data

def save_capture(db,league,data,acquired,mode,transport_date=None):
    url=source_url(league)
    rows=json.loads(data)
    if not isinstance(rows,list) or not 1<=len(rows)<=450:
        raise ValueError("expected bounded season array")
    if mode not in ('live', 'manual-shadow') or mode=='live' and len(rows)<270:
        raise ValueError('incomplete live season or unknown capture mode')
    from projection import project
    project(data,league,acquired)
    h=digest(data); t=stamp(acquired)
    with transaction(db):
        verify_chain(db,anchor())
        prior=[e for e in events(db,"capture") if e["payload"]["league"]==league and e["payload"]["mode"]==mode]
        from ledger import instant
        recorded=clock()
        if acquired>recorded or prior and acquired<=instant(prior[-1]["payload"]["acquired_utc"]):
            raise ValueError("out-of-order acquisition clock")
        payload={"league":league,"season":2026,"mode":mode,"url":url,"acquired_utc":t,
            "published_utc":None,"http_date":transport_date,"sha256":h,"bytes":len(data),"rows":len(rows),
            "previous_capture":prior[-1]["hash"] if prior else None,"rights":"OpenLigaDB / ODbL 1.0"}
        db.execute("INSERT OR IGNORE INTO blobs VALUES(?,?)",(h,data))
        return append(db,"capture",league+"/"+mode+"/"+t,payload,recorded)

def capture(db,league,path=None):
    url=source_url(league)
    if path:
        file=Path(path).resolve(strict=True)
        if file.suffix.lower()!=".json" or not file.is_file():
            raise ValueError("select an OpenLigaDB season JSON file")
        with file.open("rb") as f: data=bounded_read(f)
        return save_capture(db,league,data,clock(),"manual-shadow")
    # Manual invocations can use the current cached capture. No automatic polling.
    last=[e for e in events(db,"capture") if e["payload"]["league"]==league and e["payload"]["mode"]=="live"]
    from ledger import instant
    if last and (clock()-instant(last[-1]["payload"]["acquired_utc"])).total_seconds()<900:
        return last[-1]["hash"]
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),RefuseRedirect())
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"DragonhydraRegenesis-PFO/1 (bounded manual research)"})
    with opener.open(req,timeout=10) as response:
        if response.status!=200 or response.geturl()!=url or response.headers.get_content_type()!="application/json":
            raise ValueError("unexpected source response")
        data=bounded_read(response)
        acquired=clock()
        date=response.headers.get("Date")
    return save_capture(db,league,data,acquired,"live",date)
