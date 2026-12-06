"""Issuance and reconciliation use immutable source events in observation order."""
from datetime import timedelta
import json
from ledger import (PROTOCOL_HASH, anchor, append, canonical, clock, digest, events,
                    instant, protocol, stamp, transaction, verify_chain)
from forecast import predictions, version
from projection import eligible_history, latest, snapshot

def in_window(f):
    p=protocol()
    return f["kickoff"] is not None and instant(p["from_utc"])<=instant(f["kickoff"])<instant(p["until_exclusive_utc"])

def can_issue(f, event, cutoff, generated):
    acquired=instant(event["payload"]["acquired_utc"])
    return (event["payload"]["mode"]=="live" and f["pristine"] and in_window(f)
            and acquired<=instant(event["at"])<cutoff<generated
            and generated-acquired<=timedelta(hours=6)
            and timedelta(hours=1)<=instant(f["kickoff"])-generated<=timedelta(days=8))

def fid(f):
    return f'{f["league"]}/2026/{f["id"]}'

def assemble(f,event,cutoff,generated,estimate,model_digest):
    if not can_issue(f,event,cutoff,generated):
        raise ValueError("fixture or clocks ineligible")
    key=fid(f)
    for model,details in estimate["models"].items():
        details["forecast_id"]=f"DHR-PFO-001/{key}/{model}/v1"
    return dict(estimate,fixture=key,league=f["league"],match_id=f["id"],home=f["home"],away=f["away"],
        names=f["names"],scheduled_utc=f["kickoff"],cutoff_utc=stamp(cutoff),generated_utc=stamp(generated),
        source_acquired_utc=event["payload"]["acquired_utc"],source_published_utc=None,
        source_url=event["payload"]["url"],source_revision_raw=f["source_revision_raw"],source_sha256=event["payload"]["sha256"],
        capture_hash=event["hash"],configuration_sha256=PROTOCOL_HASH,implementation_sha256=model_digest,
        time_witness="local UTC only",protocol="DHR-PFO-001")

def played_before(rows, acquired):
    return {f["id"] for f in rows.values() if f["finished"] is True or f["score"] is not None
            or f["kickoff"] and instant(f["kickoff"])<=acquired
            or "pregame record contains match play" in f["issues"]}

def issue(db):
    n=0
    with transaction(db):
        verify_chain(db,anchor())
        captures=events(db,"capture");seen={e["ident"] for e in events(db,"forecast")}
        cutoff=clock();model_hash=version()
        for league in protocol()["competitions"]:
            e=latest(captures,league,cutoff)
            if not e:continue
            rows=snapshot(db,e);hist=eligible_history(rows,instant(e["payload"]["acquired_utc"]))
            blocked=set()
            for old in captures:
                if old["payload"]["league"]==league and old["payload"]["mode"]=="live" and old["seq"]<e["seq"]:
                    blocked.update(played_before(snapshot(db,old),instant(old["payload"]["acquired_utc"])))
            if len(hist)<30:continue
            for f in sorted(rows.values(),key=lambda x:(x["kickoff"] or "",x["id"])):
                key=fid(f)
                if key in seen or f["id"] in blocked or not can_issue(f,e,cutoff,clock()):continue
                pred=predictions(hist,f,cutoff);generated=clock()
                payload=assemble(f,e,cutoff,generated,pred,model_hash)
                append(db,"forecast",key,payload,generated);n+=1
    return n

def truth_state(fcast,row,previous=None):
    if previous and previous["status"]=="void":
        return previous
    if row is None:
        return {"status":"void","reason":"fixture disappeared","score":None}
    if row["kickoff"]!=fcast["scheduled_utc"] or (row["home"],row["away"])!=(fcast["home"],fcast["away"]):
        return {"status":"void","reason":"schedule or sides revised","score":None}
    if row["issues"]:
        return {"status":"unresolved","reason":"; ".join(row["issues"]),"score":None}
    if row["score"] is not None:
        return {"status":"final","score":row["score"],"reason":"observed finished regular time"}
    return {"status":"pending","score":None,"reason":"no confirmed regular-time result"}

def expected_changes(db,all_events):
    forecasts=[];states={};changes=[]
    lock=instant(protocol()["outcome_lock_utc"])
    for e in all_events:
        p=e["payload"]
        if e["kind"]=="forecast":
            forecasts.append(e);continue
        if e["kind"]!="capture" or p["mode"]!="live" or instant(p["acquired_utc"])>lock:continue
        rows=snapshot(db,e)
        for issued in forecasts:
            f=issued["payload"];key=f["fixture"]
            if f["league"]!=p["league"] or instant(p["acquired_utc"])<=instant(f["generated_utc"]):continue
            old=states.get(key)
            state=truth_state(f,rows.get(f["match_id"]),old)
            if state==old or old is None and state["status"]=="pending":continue
            states[key]=state
            changes.append(dict(fixture=key,forecast_hash=issued["hash"],source_hash=e["hash"],
                                acquired_utc=p["acquired_utc"],source_sha256=p["sha256"],state=state))
    return changes

def reconcile(db):
    with transaction(db):
        verify_chain(db,anchor());all_events=events(db)
        prior=[e for e in all_events if e["kind"]=="reconciliation"]
        wanted=expected_changes(db,all_events);tips={};new=0
        for i,p in enumerate(wanted):
            key=p["fixture"];payload=dict(p,prior_revision=tips.get(key))
            if i<len(prior):
                if prior[i]["payload"]!=payload:raise ValueError("reconciliation differs from evidence")
                h=prior[i]["hash"]
            else:
                h=append(db,"reconciliation",key+"/"+p["source_hash"],payload,clock());new+=1
            tips[key]=h
        if len(prior)>len(wanted):raise ValueError("unbacked reconciliation")
    return new

def verify(db):
    chain=verify_chain(db,anchor());all_events=events(db);caps=[];snapshots={};histories={}
    count=0;last_caps={};model_hash=version();tips={}
    for e in all_events:
        p=e["payload"]
        if e["kind"]=="capture":
            k=(p["league"],p["mode"]); acquired=instant(p["acquired_utc"])
            if acquired>instant(e["at"]) or p["previous_capture"]!=last_caps.get(k):raise ValueError("capture chain or clock")
            from acquire import source_url
            if p["mode"] not in ("live","manual-shadow") or p["url"]!=source_url(p["league"]) or p["published_utc"] is not None:
                raise ValueError("unauthorized source metadata")
            last_caps[k]=e["hash"];caps.append(e);rows=snapshot(db,e);snapshots[e["hash"]]=rows
            histories[e["hash"]]=eligible_history(rows,acquired)
        elif e["kind"]=="forecast":
            cutoff=instant(p["cutoff_utc"]);generated=instant(e["at"]);c=latest(caps,p["league"],cutoff)
            if c is None or c["hash"]!=p["capture_hash"]:raise ValueError("not as-of snapshot")
            f=snapshots[c["hash"]][p["match_id"]]
            for old in caps:
                if old["payload"]["league"]==p["league"] and old["payload"]["mode"]=="live" and old["seq"]<c["seq"]:
                    if f["id"] in played_before(snapshots[old["hash"]],instant(old["payload"]["acquired_utc"])):
                        raise ValueError("fixture previously appeared played")
            expected=assemble(f,c,cutoff,generated,predictions(histories[c["hash"]],f,cutoff),model_hash)
            if canonical(expected)!=canonical(p) or e["ident"]!=fid(f):raise ValueError("forecast replay mismatch")
            count+=1
        elif e["kind"]!="reconciliation":
            raise ValueError("unknown event type")
    wanted=expected_changes(db,all_events);rec=[e for e in all_events if e["kind"]=="reconciliation"]
    if len(rec)>len(wanted):raise ValueError("excess reconciliations")
    for e,p in zip(rec,wanted):
        key=p["fixture"]
        if e["payload"]!=dict(p,prior_revision=tips.get(key)) or e["ident"]!=key+"/"+p["source_hash"]:
            raise ValueError("invalid outcome revision")
        tips[key]=e["hash"]
    return dict(chain,forecasts=count,model_records=count*len(protocol()["models"]),captures=len(caps),
                reconciliations=len(rec),pending_reconciliations=len(wanted)-len(rec))
