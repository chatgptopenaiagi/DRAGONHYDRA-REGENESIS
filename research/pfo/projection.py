"""Project the raw source into explicitly timed regular-time facts."""
from datetime import timedelta
import json
from ledger import instant, raw, stamp

def positive(x):
    return type(x) is int and x>0

def project(data, league, acquired):
    rows=json.loads(data); out={}
    for row in rows:
        key=row.get("matchID")
        if not positive(key) or key in out or row.get("leagueShortcut")!=league or row.get("leagueSeason")!=2026:
            raise ValueError("ambiguous fixture identity, competition or season")
        teams=[row.get(n) or {} for n in ("team1","team2")]
        ids=[t.get("teamId") for t in teams]
        names=[t.get("teamName") for t in teams]
        issues=[]
        if not all(positive(i) for i in ids) or ids[0]==ids[1] or not all(isinstance(n,str) and n.strip() for n in names):
            issues.append("invalid sides")
        try: kickoff=instant(row.get("matchDateTimeUTC"))
        except (ValueError,TypeError): kickoff=None;issues.append("missing explicit kickoff")
        if not positive((row.get("group") or {}).get("groupOrderID")):
            issues.append("missing round")
        finished=row.get("matchIsFinished")
        results=row.get("matchResults")
        goals=row.get("goals")
        if type(finished) is not bool or not isinstance(results,list) or not isinstance(goals,list):
            issues.append("missing status, results or goals")
        changed=row.get("lastUpdateDateTime")
        if changed:
            from datetime import datetime
            try:
                dt=datetime.fromisoformat(changed)
                if dt.tzinfo is not None and dt>acquired or dt.tzinfo is None and dt>acquired.replace(tzinfo=None)+timedelta(hours=14):
                    issues.append("source revision dated in future")
            except (TypeError,ValueError):
                issues.append("invalid revision timestamp")
        finals=[r for r in results or [] if isinstance(r,dict) and type(r.get("resultTypeID")) is int and r["resultTypeID"]==2]
        score=None
        if finished is True:
            if len(finals)==1 and finals[0].get("resultTypeKind") in (None,"After90Minutes") and all(type(finals[0].get(k)) is int and 0<=finals[0][k]<=99 for k in ("pointsTeam1","pointsTeam2")):
                score=[finals[0]["pointsTeam1"],finals[0]["pointsTeam2"]]
            else: issues.append("ambiguous regular-time result")
            if not kickoff or kickoff+timedelta(minutes=90)>=acquired: issues.append("premature final score")
        elif kickoff and kickoff>acquired and (results or goals):
            issues.append("pregame record contains match play")
        out[key]={"id":key,"league":league,"home":ids[0],"away":ids[1],"names":names,
                  "kickoff":stamp(kickoff) if kickoff else None,"finished":finished,"score":score,
                  "pristine":finished is False and results==[] and goals==[] and not issues,
                  "source_revision_raw":changed,"issues":issues}
    return out

def snapshot(db,event):
    p=event["payload"]
    return project(raw(db,p["sha256"]),p["league"],instant(p["acquired_utc"]))

def eligible_history(rows, acquired):
    return sorted([(r["kickoff"],r["id"],r["home"],r["away"],*r["score"]) for r in rows.values()
                   if not r["issues"] and r["score"] is not None and instant(r["kickoff"])+timedelta(minutes=90)<acquired])

def latest(captures, league, cutoff):
    return next((e for e in reversed(captures) if e["payload"]["league"]==league and e["payload"]["mode"]=="live"
                 and instant(e["payload"]["acquired_utc"])<cutoff and instant(e["at"])<cutoff),None)
