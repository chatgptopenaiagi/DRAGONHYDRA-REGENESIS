"""Sportmonks V3, explicit single-page captures. No pagination URLs are followed."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import http.client
import json
import re
import sqlite3
import ssl
import uuid
from urllib.parse import urlencode
from common import STATE
from sportsdb_http import bounded_get,classify,expiry,utc,stamp
from sportsdb_capture import journal,digest,decisions,store_event,sensitive,snapshot,read_capture
from sportmonks_prices import includes, window_rows, restriction
from sportsdb_normalize import provider_id,score,unique_fields,references

BASE=STATE/"sportmonks"
HOST="api.sportmonks.com"
ENTITIES={"leagues":"League","range":"Fixture","detail":"Fixture","odds":"Odd","team-window":"Fixture"}
def route(op,opts):
    if op not in ENTITIES:raise ValueError("Unknown operation")
    page=opts.get("page",1)
    if type(page)!=int or not 1<=page<=10000:raise ValueError("Invalid page")
    query={}
    if op=="team-window":
        start=date.fromisoformat(opts["start"])
        days=opts.get("days",14)
        if type(days) is not int or not 1<=days<=31 or set(opts)-{"start","days","page","categories"}:
            raise ValueError("Use 1 to 31 calendar days")
        end=start+timedelta(days=days-1)
        path=f"fixtures/between/{start}/{end}/8"
        chosen=includes(opts.get("categories"))
        if chosen:query["include"]=";".join(chosen)
        query.update(timezone="UTC",per_page=25)
    elif op=="range":
        first=date.fromisoformat(opts["start"]);end=date.fromisoformat(opts["end"])
        if not 0<=(end-first).days<100:raise ValueError("Use 1 to 100 calendar days")
        path=f"fixtures/between/{first}/{end}"
        if opts.get("populate") is True:query.update(filters="populate",per_page=1000)
        else:query.update(include="participants;scores",per_page=50)
    elif op=="detail":
        path="fixtures/"+provider_id(opts.get("fixture"));query["include"]="participants;scores"
    elif op=="odds":path="odds/pre-match/fixtures/"+provider_id(opts.get("fixture"))
    else:path="leagues"
    if op!="detail":query["page"]=page
    return "https://"+HOST+"/v3/football/"+path+("?"+urlencode(query) if query else "")
def wire(url,key):
    return bounded_get(HOST,url.split(HOST,1)[1],{"Accept":"application/json","Accept-Encoding":"identity","Authorization":key,"User-Agent":"DragonHydra-Odds-Observatory/1.0"})
def number(v):
    return v if type(v)==int and 0<=v<=2147483647 else None
def plans(obj):
    found=[]
    subs=obj.get("subscription",[])
    for s in subs[:8] if isinstance(subs,list) else []:
        if not isinstance(s,dict):continue
        entries=s.get("plans")
        for p in entries[:8] if isinstance(entries,list) else []:
            name=p.get("plan") if isinstance(p,dict) else None
            if isinstance(name,str) and ("football" in name.lower() or str(p.get("sport","")).lower() in ("football","soccer")) and re.fullmatch(r"[A-Za-z0-9 .()+-]{1,70}",name):found.append(name)
    return list(dict.fromkeys(found))
def normalize(obj,op,opts):
    rows=obj["data"]
    if isinstance(rows,dict) and op=="detail":rows=[rows]
    if not isinstance(rows,list) or len(rows)>1000:raise ValueError("Invalid Sportmonks collection")
    if op=="team-window":return window_rows(rows,opts)
    items=[];held=[]
    ids=Counter(str(r.get("id")) for r in rows if isinstance(r,dict))
    for r in rows:
        try:
            if not isinstance(r,dict):raise ValueError()
            ident=provider_id(r["id"])
            if ids[ident]!=1:raise ValueError("Duplicate identity")
            if op=="odds":
                if provider_id(r["fixture_id"])!=provider_id(opts["fixture"]):raise ValueError()
                continue
            if r.get("sport_id")!=1:raise ValueError("Unexpected sport")
            name=r["name"]
            if not isinstance(name,str) or not name.strip() or len(name)>240:raise ValueError()
            if op=="leagues":
                items.append(dict(kind="league",id=ident,name=name,country_id=r.get("country_id")));continue
            if op=="detail" and ident!=provider_id(opts["fixture"]):raise ValueError()
            day=date.fromisoformat(r["starting_at"][:10])
            if op=="range" and not opts["start"]<=day.isoformat()<=opts["end"]:raise ValueError("Outside requested dates")
            t=number(r.get("starting_at_timestamp"))
            kickoff=datetime.fromtimestamp(t,timezone.utc).isoformat() if t is not None else None
            sides={}
            for part in r.get("participants") or []:
                side=(part.get("meta") or {}).get("location")
                if side not in ("home","away") or side in sides:raise ValueError("Ambiguous participant")
                label=part.get("name")
                if not isinstance(label,str) or not label.strip() or len(label)>220:raise ValueError("Invalid participant")
                sides[side]=(provider_id(part["id"]),label)
            league=provider_id(r["league_id"])
            if set(sides)!={"home","away"}:
                held.append({"id":ident,"day":str(day),"name":name,"reason":"participants absent; retrieve fixture detail"});continue
            if sides["home"][0]==sides["away"][0]:raise ValueError()
            goals={}
            for s in r.get("scores") or []:
                if s.get("description")!="CURRENT":continue
                g=s.get("score") or {};side=g.get("participant")
                if side not in sides or side in goals or provider_id(s.get("participant_id"))!=sides[side][0]:raise ValueError("Score participant mismatch")
                goals[side]=score(g.get("goals"))
            if goals and (set(goals)!={"home","away"} or None in goals.values()):raise ValueError("Incomplete scores")
            item=dict(kind="event",id=ident,name=name,day=str(day),kickoff_utc=kickoff,league_id=league,home=sides["home"][1],
                away=sides["away"][1],home_id=sides["home"][0],away_id=sides["away"][0],home_goals=goals.get("home"),away_goals=goals.get("away"),
                score_basis="CURRENT" if goals else None,state_id=r.get("state_id"))
            items.append(item)
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError):held.append({"reason":"invalid or mismatched observation"})
    if op=="odds" and not held:items=[dict(kind="odds availability",id=provider_id(opts["fixture"]),name="Fixture "+opts["fixture"],records_on_page=len(rows),page=opts.get("page",1))]
    return items,held
def remaining_wait(db,entity,now):
    row=db.execute("SELECT wait_until FROM captures WHERE json_extract(meta,'$.entity_type')=? AND wait_until>? ORDER BY wait_until DESC LIMIT 1",(entity,stamp(now))).fetchone()
    return row[0] if row else None

def collect(op,opts,key,confirmed,base=BASE,send=wire,clock=utc,refs=references,mode="provider response"):
    url=route(op,opts);entity=ENTITIES[op]
    if not key:return {"status":"missing_key"}
    if not confirmed:return {"status":"confirmation_required"}
    if not isinstance(key,str) or not 1<=len(key)<=512 or not all(33<=ord(c)<=126 for c in key) or key in url:return {"status":"invalid_credential"}
    with journal(base) as db:
        db.execute("BEGIN IMMEDIATE");beg=clock();wait=remaining_wait(db,entity,beg)
        if wait:return {"status":"cooldown","entity_type":entity,"wait_until":wait}
        body=None;code=None;headers={};complete=False;obj={};valid=False
        try:code,headers,body,complete=send(url,key)
        except ssl.SSLError:status="tls_failure"
        except (OSError,http.client.HTTPException):status="network_unavailable"
        else:
            status=classify(code,headers,body,complete)
            if complete:
                try:
                    parsed=json.loads(body,object_pairs_hook=unique_fields)
                    if isinstance(parsed,dict):obj=parsed;valid=True
                except (ValueError,UnicodeError,RecursionError):pass
        now=clock();at=stamp(now)
        echo=bool(body and (key.encode() in body or sensitive(obj,key)))
        quota=obj.get("rate_limit") or {};quota=quota if isinstance(quota,dict) else {}
        remaining=number(quota.get("remaining"));reset=number(quota.get("resets_in_seconds"))
        reported=quota.get("requested_entity");reported=reported if reported in ("Fixture","League","Odd","Odds","PreMatchOdd","PreMatchOdds") else None
        exhausted=status=="rate_limited" or remaining==0
        wait=None;declared=None
        if exhausted:
            floor=now+timedelta(seconds=max(reset or 0,1))
            if "retry-after" in headers or reset is None:
                other,declared=expiry(headers,now);floor=max(floor,datetime.fromisoformat(other))
            wait=stamp(floor)
        imported=[];dec=[];held=[];retain=False
        if status=="captured" and (not valid or "data" not in obj):status="invalid_payload"
        if status=="captured" and echo:status="credential_echo_withheld"
        if status=="captured":
            try:
                items,held=normalize(obj,op,opts);retain=True
                try:dec,imported=decisions(db,items,refs)
                except (sqlite3.Error,OSError,RuntimeError,ValueError,KeyError):status="reference_unavailable"
            except (TypeError,ValueError,KeyError,RecursionError):status="invalid_payload"
        page=obj.get("pagination") or {};page=page if isinstance(page,dict) else {}
        m=dict(schema="dhr.sportmonks.capture.v1",source="sportmonks",source_mode=mode,tier="V3",entity_type=entity,
            reported_entity=reported,remaining=remaining,resets_in_seconds=reset,quota_exhausted=exhausted,wait_until=wait,retry_after=declared,
            observed_plans=[] if echo else plans(obj),page=number(page.get("current_page")),has_more=page.get("has_more") is True,
            operation=op,url=url,event_id=uuid.uuid4().hex,requested_utc=stamp(beg),acquired_utc=at,evidence_cutoff_utc=at,source_published_utc=None,
            http_status=code,status=status,raw_sha256=digest(body) if complete else None,partial_sha256=digest(body) if body is not None and not complete else None,
            raw_retained=retain,body_bytes_read=len(body) if body is not None else None,imported=len(imported),decisions=dec,held=held)
        if op=="team-window":
            m["categories"]=opts["categories"]
            if code==403 and status=="access_forbidden":
                m["restriction"]=restriction({} if echo else obj,opts["categories"])
        return store_event(db,m,body if retain else None,imported)
def view(base=BASE,offset=0):
    v=snapshot(base,offset=offset);quota={}
    if not v['events']:return dict(v,quotas={})
    with journal(base,readonly=True) as db:
        for entity in set(ENTITIES.values()):
            row=db.execute("SELECT meta FROM captures WHERE json_extract(meta,'$.entity_type')=? AND (json_extract(meta,'$.remaining') IS NOT NULL OR status='rate_limited') ORDER BY seq DESC LIMIT 1",(entity,)).fetchone()
            if row:
                m=json.loads(row[0]);quota[entity]={k:m.get(k) for k in ("remaining","resets_in_seconds","reported_entity","observed_plans","acquired_utc","source_mode")};quota[entity]["wait_until"]=remaining_wait(db,entity,utc())
    v["quotas"]=quota;return v
