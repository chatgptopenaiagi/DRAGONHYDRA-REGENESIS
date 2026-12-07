"""Outcome-keyed football observations and conservative matching against existing local evidence."""
import json
import re
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from common import ROOT, STATE, check, events, fixed_hash, ledger

def text(row,k,limit=220):
    v=row.get(k)
    if v is None or v=="":return None
    if not isinstance(v,str) or len(v)>limit or any(ord(c)<32 for c in v):raise ValueError("Invalid text field")
    return v.strip() or None
def provider_id(v):
    if type(v) not in (int,str) or not re.fullmatch(r"[1-9]\d{0,11}",str(v),re.ASCII):raise ValueError("Invalid identity")
    return str(v)
def score(v):
    if v in ("",None):return None
    if type(v) not in (int,str) or not re.fullmatch(r"\d{1,2}",str(v),re.ASCII):raise ValueError("Invalid score")
    return int(v)
def unique_fields(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("Duplicate JSON field")
        result[k]=v
    return result
def parse(body,tier,op,q,acquired):
    obj=json.loads(body,object_pairs_hook=unique_fields)
    team=op.startswith("team")
    field=("teams" if team else "event" if op=="event-name" else "events") if tier=="V1" else ("schedule" if op=="upcoming" else "lookup" if op.endswith("id") else "search")
    if not isinstance(obj,dict) or field not in obj:raise ValueError("Missing collection")
    rows=obj[field]
    if rows is None:rows=[]
    if not isinstance(rows,list) or len(rows)>150:raise ValueError("Invalid collection")
    items=[];held=Counter()
    for r in rows:
        try:
            if not isinstance(r,dict):raise ValueError()
            if (text(r,"strSport") or "").casefold() not in ("soccer","football"):
                held["unconfirmed football sport"]+=1;continue
            key=provider_id(r.get("idTeam" if team else "idEvent"))
            if op.endswith("-id") and key!=q:raise ValueError()
            league=text(r,"strLeague")
            if team:
                name=text(r,"strTeam")
                if not name:raise ValueError()
                item=dict(kind="team",id=key,name=name,league=league,country=text(r,"strCountry"),founded=text(r,"intFormedYear") if isinstance(r.get("intFormedYear"),str) else None)
            else:
                day=date.fromisoformat(r["dateEvent"]);home=text(r,"strHomeTeam");away=text(r,"strAwayTeam")
                if not home or not away or simplify(home)==simplify(away):raise ValueError()
                lg=provider_id(r["idLeague"]);hg=score(r.get("intHomeScore"));ag=score(r.get("intAwayScore"))
                if (hg is None)!=(ag is None):raise ValueError()
                status=text(r,"strStatus");instant=text(r,"strTimestamp");kickoff=None
                if instant:
                    d=datetime.fromisoformat(instant.replace("Z","+00:00"))
                    if d.tzinfo:kickoff=d.astimezone(timezone.utc).isoformat()
                if op=="upcoming":
                    if lg!=q:raise ValueError()
                    if day<acquired.date() or (kickoff and datetime.fromisoformat(kickoff)<acquired) or hg is not None or (status or "").casefold() in ("finished","match finished","ft","cancelled"):
                        held["outside upcoming schedule"]+=1;continue
                item=dict(kind="event",id=key,name=text(r,"strEvent") or home+" – "+away,day=day.isoformat(),home=home,away=away,league=league,league_id=lg,
                          home_id=provider_id(r["idHomeTeam"]) if r.get("idHomeTeam") else None,away_id=provider_id(r["idAwayTeam"]) if r.get("idAwayTeam") else None,
                          kickoff_utc=kickoff,reported_time=text(r,"strTime"),home_goals=hg,away_goals=ag,status=status)
            items.append(item)
        except (ValueError,TypeError,KeyError,OverflowError):held["malformed or mismatched observation"]+=1
    counts=Counter((i["kind"],i["id"]) for i in items)
    held["duplicate provider ID in response"]+=sum(n for n in counts.values() if n>1)
    return [i for i in items if counts[(i["kind"],i["id"])]==1],{k:v for k,v in held.items() if v}

def simplify(s):
    folded=unicodedata.normalize("NFKD",s.casefold()).replace("ß","ss")
    return " ".join(re.findall(r"[a-z0-9]+","".join(c for c in folded if not unicodedata.combining(c))))
def similar(a,b):
    x,y=simplify(a),simplify(b)
    if x==y:return True
    omit={"fc","afc","sc","cf","sv","vfl","vfb","tsg","1","04","1899","club","de","the"}
    sx=set(x.split())-omit;sy=set(y.split())-omit
    return bool(sx and sy and (sx<=sy or sy<=sx))

def references(items):
    dates={i["day"] for i in items if i["kind"]=="event"}
    if not dates:return [],[]
    days={str(date.fromisoformat(d)+timedelta(days=n)) for d in dates for n in (-1,0,1)}
    with ledger() as (db,_):
        sealed=[(f["payload"]["scheduled_utc"][:10],*f["payload"]["names"],f["hash"]) for f in events(db,"forecast")]
    base=STATE/"historical";mark=json.loads(check(base/"active.json",ROOT).read_bytes())
    dbfile=check(base/fixed_hash(mark["stage"])/"stage.sqlite3",ROOT)
    with closing(sqlite3.connect(dbfile.as_uri()+"?mode=ro",uri=True)) as db:
        history=db.execute("SELECT day,home,away,id,hg,ag FROM matches WHERE day IN ("+",".join("?" for _ in days)+")",tuple(days)).fetchall()
    return sealed,history

def match(item,sealed,history):
    if item["kind"]=="team":return None,None
    d,h,a=item["day"],item["home"],item["away"]
    for day,home,away,ref in sealed:
        near=abs((date.fromisoformat(d)-date.fromisoformat(day)).days)<=1
        if near and ((similar(h,home) and similar(a,away)) or (similar(a,home) and similar(h,away))):return "protected sealed fixture",ref
        if near and (similar(h,home) or similar(a,away)):return "ambiguous sealed identity",ref
    matched=[r for r in history if r[0]==d and similar(h,r[1]) and similar(a,r[2])]
    if len(matched)>1:return "ambiguous historical identity",None
    if matched:
        r=matched[0]
        if (simplify(h),simplify(a))!=(simplify(r[1]),simplify(r[2])):return "possible historical alias",r[3]
        if item["home_goals"] is None or (item["home_goals"],item["away_goals"])==tuple(r[4:]):return "already historical",r[3]
        return "historical revision",r[3]
    if any(similar(h,r[1]) or similar(a,r[2]) or (similar(a,r[1]) and similar(h,r[2])) for r in history):return "possible historical overlap",None
    return None,None
