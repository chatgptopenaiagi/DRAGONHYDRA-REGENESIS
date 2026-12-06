"""Joined only through sealed fixture and label identities. Empty cohorts retain null metrics."""
from collections import Counter, defaultdict
from datetime import timedelta
import math
import random
from statistics import mean
from ledger import clock, events, instant, protocol, stamp
from forecast import LABELS, outcome
from workflow import expected_changes, fid, in_window
from projection import snapshot

def scores(p,y):
    if set(p)!=set(LABELS) or y not in LABELS or any(not math.isfinite(v) or not 0<v<1 for v in p.values()) or abs(sum(p.values())-1)>1e-10:
        raise ValueError("invalid probability or truth label")
    return (sum((p[k]-(k==y))**2 for k in LABELS),-math.log(p[y]),int(max(LABELS,key=p.get)==y))

def stats(rows,model):
    if not rows:return {"n":0,"brier":None,"log_loss":None,"accuracy":None,"calibration":[],"ece":None,"top_probability_bins":[]}
    vals=[];bins=defaultdict(list);top_bins=defaultdict(list)
    for f,y in rows:
        p=f["models"][model]["p"];vals.append(scores(p,y))
        top_bins[min(int(max(p.values())*10),9)].append(vals[-1])
        for k in LABELS:bins[k,min(int(p[k]*10),9)].append((p[k],int(k==y)))
    cal=[]
    for (k,b),pairs in sorted(bins.items()):
        cal.append(dict(outcome=k,bin=b,n=len(pairs),forecast=mean(x for x,_ in pairs),observed=mean(y for _,y in pairs)))
    return {"n":len(rows),"brier":mean(v[0] for v in vals),"log_loss":mean(v[1] for v in vals),
            "accuracy":mean(v[2] for v in vals),"calibration":cal,
            "top_probability_bins":[{"bin":b,"n":len(z),"brier":mean(v[0] for v in z),"log_loss":mean(v[1] for v in z),
                "accuracy":mean(v[2] for v in z)} for b,z in sorted(top_bins.items())],
            "ece":sum(c["n"]*abs(c["forecast"]-c["observed"]) for c in cal)/(3*len(rows))}

def interval(rows):
    groups=defaultdict(list)
    for f,y in rows:
        day=instant(f["scheduled_utc"]).date()
        g=day-timedelta(days=day.weekday())
        groups[g].append(scores(f["models"]["ensemble"]["p"],y)[1]-scores(f["models"]["frequency"]["p"],y)[1])
    out={"n":len(rows),"scored_weeks":len(groups),"delta":mean(v for a in groups.values() for v in a) if rows else None,"ci975":None}
    if len(groups)<12 or len(rows)<100:return out
    n=(max(groups)-min(groups)).days//7+1;start=min(groups)
    weeks=[groups.get(start+timedelta(weeks=i),[]) for i in range(n)]
    packed=[(len(v),sum(v)) for v in weeks];rng=random.Random(20261206);draws=[]
    for _ in range(2000):
        indices=[]
        while len(indices)<n:
            first=rng.randrange(n);indices.extend((first+j)%n for j in range(4))
        den=sum(packed[i][0] for i in indices[:n])
        if den:draws.append(sum(packed[i][1] for i in indices[:n])/den)
    if len(draws)==2000:
        draws.sort();out["ci975"]=[draws[24],draws[1975]]
    return out

def risk(rows):
    ranked=sorted(rows,key=lambda pair:(pair[0]["models"]["ensemble"]["entropy_bits"],pair[0]["fixture"]))
    accum=[0.,0.];curve=[]
    for i,(f,y) in enumerate(ranked,1):
        b,l,_=scores(f["models"]["ensemble"]["p"],y);accum[0]+=b;accum[1]+=l
        curve.append(dict(n=i,coverage=i/len(rows),brier=accum[0]/i,log_loss=accum[1]/i))
    groups={}
    for decision in ("predict","abstain"):
        sub=[r for r in rows if r[0]["decision"]==decision]
        groups[decision]={"n":len(sub),"coverage":len(sub)/len(rows) if rows else None,
                          "ensemble":stats(sub,"ensemble"),"frequency_same_fixtures":stats(sub,"frequency")}
    return {"entropy_ranked_descriptive":curve,"gate":groups}

def report(db,now=None):
    now=now or clock();p=protocol();limit=min(now,instant(p["outcome_lock_utc"]))
    ev=events(db);caps=[e for e in ev if e["kind"]=="capture" and instant(e["payload"]["acquired_utc"])<=limit]
    fixtures={};universe={};alerts=[];latest_live={};manual=[]
    for e in caps:
        c=e["payload"];rows=snapshot(db,e)
        if c["mode"]!="live":
            manual.append(dict(league=c["league"],acquired=c["acquired_utc"],rows=len(rows),hash=e["hash"],
                source_sha256=c["sha256"],confirmed_results=sum(f["score"] is not None and not f["issues"] for f in rows.values()),
                pristine_schedules=sum(f["pristine"] for f in rows.values())));continue
        latest_live[c["league"]]=c
        for f in rows.values():
            if in_window(f):universe[fid(f)]=f
        fixtures[c["league"]]=rows
    for league,rows in fixtures.items():
        alerts.extend({"fixture":fid(f),"reason":"; ".join(f["issues"])} for f in rows.values() if f["issues"])
    issued={e["ident"]:dict(e["payload"],receipt=e["hash"]) for e in ev if e["kind"]=="forecast" and instant(e["at"])<=limit}
    revisions={};states={}
    for e in ev:
        if e["kind"]=="reconciliation" and instant(e["payload"]["acquired_utc"])<=limit and instant(e["at"])<=now:
            c=e["payload"];revisions.setdefault(c["fixture"],[]).append(dict(c,receipt=e["hash"]))
            states[c["fixture"]]=c["state"]
    wanted=expected_changes(db,[e for e in ev if instant(e["at"])<=now])
    expected={c["fixture"]:c for c in wanted if instant(c["acquired_utc"])<=limit}
    for key,c in expected.items():
        if not revisions.get(key) or revisions[key][-1]["source_hash"]!=c["source_hash"]:
            states[key]={"status":"unresolved","reason":"reconciliation pending","score":None}
    for k,s in states.items():
        if s["status"] in ("void","unresolved"):alerts.append(dict(fixture=k,reason=s["reason"]))
        if len(revisions.get(k,[]))>1:alerts.append(dict(fixture=k,reason="linked outcome revision"))
    scored=[(f,LABELS[outcome(*states[k]["score"])]) for k,f in issued.items() if states.get(k,{}).get("status")=="final"]
    cohorts={};gates=[]
    for league in p["competitions"]:
        pairs=[v for v in scored if v[0]["league"]==league]
        due={k for k,f in universe.items() if f["league"]==league and instant(f["kickoff"])<=limit}
        keys={k for k,f in issued.items() if f["league"]==league}
        denominator=due|keys;coverage=len(keys)/len(denominator) if denominator else None
        ascertain=len(pairs)/len(keys) if keys else None
        primary=interval(pairs);ci=primary["ci975"]
        passes=bool(ci and coverage is not None and coverage>=.8 and ascertain>=.9 and primary["delta"]<=-.01 and ci[1]<0)
        gates.append(passes)
        months=defaultdict(list)
        for f,y in pairs:months[f["scheduled_utc"][:7]].append((f,y))
        monthly=[];last=None;last_difference=None;last_month=None
        for month,rr in sorted(months.items()):
            v=stats(rr,"ensemble")["log_loss"]
            diff=v-stats(rr,"frequency")["log_loss"]
            year,number=map(int,month.split("-"));index=year*12+number
            consecutive=last_month==index-1
            monthly.append(dict(month=month,n=len(rr),log_loss=v,paired_minus_frequency=diff,
                loss_change_from_previous_month=v-last if consecutive else None,
                paired_change_from_previous_month=diff-last_difference if consecutive else None))
            last,last_difference,last_month=v,diff,index
        cohorts[league]={"observed_window_ids":sum(f["league"]==league for f in universe.values()),"due_or_issued":len(denominator),
            "issued":len(keys),"missed":sorted(due-keys),"score_ascertainment":ascertain,"coverage":coverage,"scored":len(pairs),
            "gate_predict":sum(issued[k]["decision"]=="predict" for k in keys),"primary":primary,
            "metrics":{m:stats(pairs,m) for m in p["models"]},"monthly":monthly,"risk":risk(pairs)}
    upcoming=sorted([f for rows in fixtures.values() for f in rows.values() if in_window(f) and not f["finished"] and instant(f["kickoff"])>now],key=lambda f:(f["kickoff"],fid(f)))
    return {"study":p["id"],"as_of_utc":stamp(now),"sources":latest_live,"manual_shadow":manual,"cohorts":cohorts,
        "upcoming":upcoming,"forecasts":list(issued.values()),"outcomes":states,"revisions":revisions,"alerts":alerts,
        "scored":len(scored),"promoted":False,"status":"Collecting prospective outcomes" if now<instant(p["outcome_lock_utc"]) else
        ("Independent prospective replication required" if all(gates) else "Registered bar failed or evidence insufficient")}
