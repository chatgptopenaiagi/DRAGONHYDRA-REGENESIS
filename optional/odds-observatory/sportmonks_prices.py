"""Interpret a single Liverpool fixture page, preserving Sportmonks' outcome labels."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import re
from decimal import Decimal, InvalidOperation
import math

OUTCOMES = ("home", "draw", "away")
LABELS = {"1": "home", "x": "draw", "2": "away", **{side: side for side in OUTCOMES}}


def utc_instant(value):
    """The endpoint explicitly requests UTC. Normalize either documented timestamp form."""
    if not isinstance(value, str) or len(value) > 40 or len(value) < 19:
        return None
    try:
        instant = datetime.fromisoformat(value)
        return (instant if instant.tzinfo else instant.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        return None


CATEGORIES = {"participants":"participants", "scores":"scores", "odds":"odds",
              "predictions":"predictions.type", "xg":"xGFixture.type"}


def includes(categories):
    if (not isinstance(categories, list) or len(categories)>len(CATEGORIES)
        or any(type(c) is not str or c not in CATEGORIES for c in categories)
        or len(set(categories))!=len(categories)):
        raise ValueError("Select known data categories once each")
    return [v for k,v in CATEGORIES.items() if k in categories]


def restriction(obj, categories):
    fields=[]
    for record in [obj,obj.get("error"),*(obj["errors"][:8] if isinstance(obj.get("errors"),list) else [])]:
        if isinstance(record,dict):
            fields.extend(record[k][:500] for k in ("message","resource","error","detail") if isinstance(record.get(k),str))
    text=" ".join(fields).lower()
    terms={"predictions":r"\bprediction(s)?\b","xg":r"\bxg(fixture)?\b|expected goals","odds":r"\bodds\b",
           "scores":r"\bscores?\b","participants":r"\bparticipants?\b"}
    marked=[c for c in categories if re.search(terms[c],text)]
    candidates=marked or [c for c in categories if c in ("predictions","xg","odds")] or list(categories)
    return {"candidates":candidates,"basis":"named in provider response" if marked else
            "possible include or league entitlement; provider did not identify a category"}


def window_rows(rows,opts):
    from sportsdb_normalize import provider_id,score
    categories=opts["categories"]
    includes(categories)
    start=date.fromisoformat(opts["start"])
    stop=start+timedelta(days=opts["days"])
    counts=Counter(str(r.get("id")) for r in rows if isinstance(r,dict))
    items,held=[],[]
    for r in rows:
        try:
            fid=provider_id(r["id"])
            when=utc_instant(r.get("starting_at"))
            if not when or r.get("sport_id")!=1 or counts[fid]!=1 or not start<=date.fromisoformat(when[:10])<stop:
                raise ValueError("Unexpected identity or clock")
            if r.get("starting_at_timestamp") is not None and r["starting_at_timestamp"]!=datetime.fromisoformat(when).timestamp():
                raise ValueError("Fixture clocks disagree")
            sides={}
            for part in (r.get("participants") or []) if "participants" in categories else []:
                side=part["meta"]["location"]
                name=part["name"]
                if side not in ("home","away") or side in sides or not isinstance(name,str) or not 1<=len(name.strip())<=220:
                    raise ValueError("Invalid participant")
                sides[side]=(provider_id(part["id"]),name)
            has_pair=set(sides)=={"home","away"}
            if has_pair:
                ids={p[0] for p in sides.values()}
                if "8" not in ids or len(ids)!=2:raise ValueError("Wrong team")
            goals={}
            for entry in (r.get("scores") or []) if "scores" in categories else []:
                if entry.get("description")!="CURRENT":continue
                side=entry["score"]["participant"]
                if side not in ("home","away") or side in goals or (side in sides and provider_id(entry["participant_id"])!=sides[side][0]):
                    raise ValueError("Invalid CURRENT score labels")
                goals[side]=score(entry["score"]["goals"])
            if goals and (set(goals)!={"home","away"} or None in goals.values()):raise ValueError("Incomplete CURRENT score")
            market=market_values({"id":r["id"],**{k:r[k] for k in ("predictions","odds") if k in r and k in categories}})
            expected={}
            for entry in (r.get("expected") or r.get("xGFixture") or []) if "xg" in categories else []:
                if (entry.get("type") or {}).get("code")!="expected-goals":continue
                side=entry.get("location")
                val=(entry.get("data") or {}).get("value")
                if entry.get("fixture_id")!=r["id"] or side not in ("home","away") or side in expected:
                    raise ValueError("Ambiguous expected-goals record")
                if side in sides and provider_id(entry["participant_id"])!=sides[side][0]:raise ValueError("Wrong xG participant")
                if type(val) not in (int,float) or not 0<=val<=100:raise ValueError("Invalid expected goals")
                expected[side]=val
            item={"id":fid,"kind":"event","name":str(r.get("name") or f"Fixture {fid}")[:240],
                  "league_id":provider_id(r["league_id"]),"day":when[:10],"kickoff_utc":when,"market":market,
                  "expected_goals":expected,"home_goals":goals.get("home"),"away_goals":goals.get("away"),
                  "score_basis":"CURRENT" if goals else None}
            for side in ("home","away"):
                item[side+"_id"],item[side]=sides.get(side,(None,None))
            if has_pair:items.append(item)
            else:held.append({"reason":"Unresolved participant identities; preview only","preview":item})
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError):
            held.append({"reason":"Invalid or out-of-scope fixture"})
    return items,held


def market_values(fixture):
    prices = []
    for odd in fixture.get("odds") or []:
        if not isinstance(odd, dict) or odd.get("fixture_id") != fixture["id"]:
            continue
        if odd.get("market_description") != "Fulltime Result" or odd.get("market_id") != 1:
            continue
        if odd.get("suspended") is not False or odd.get("stopped") is not False:
            continue
        side = LABELS.get(str(odd.get("label")).lower())
        book = odd.get("bookmaker_id")
        if not side or type(book) is not int or book < 1:
            continue
        try:
            price = Decimal(str(odd["value"]))
            if not price.is_finite() or not 1 < price <= 100000:
                continue
        except (InvalidOperation, ValueError, KeyError):
            continue
        prices.append({"outcome": side, "decimal": str(price), "bookmaker_id": book,
                       "updated_utc": utc_instant(odd.get("latest_bookmaker_update") or odd.get("updated_at"))})
    best = {side: max((p for p in prices if p["outcome"] == side),
                     key=lambda p: Decimal(p["decimal"]), default=None) for side in OUTCOMES}
    estimates = [p for p in fixture.get("predictions") or [] if isinstance(p, dict)
                 and p.get("fixture_id") == fixture["id"] and isinstance(p.get("type"), dict)
                 and p["type"].get("code") == "fulltime-result-probability"]
    percent = estimates[0].get("predictions") if len(estimates) == 1 else None
    valid = isinstance(percent, dict) and all(type(percent.get(k)) in (int, float)
              and 0 <= percent[k] <= 100 and math.isfinite(percent[k]) for k in OUTCOMES)
    if valid and abs(sum(percent[k] for k in OUTCOMES) - 100) <= 0.11:
        percent = {side: percent[side] for side in OUTCOMES}
    else:
        percent = None
    return {"prices": prices, "best": best, "provider_percent": percent,
            "prediction_updated_utc": utc_instant(estimates[0].get("updated_at")) if percent else None}


def sealed_comparison(row, forecasts):
    from sportsdb_normalize import simplify
    def names(values):
        return tuple(simplify(name) for name in values)
    if not row.get("home") or not row.get("away"):
        return {"status":"Participant identities unavailable."}
    pair = names([row["home"], row["away"]])
    hits = [e for e in forecasts if names(e["payload"]["names"]) == pair
            and utc_instant(e["payload"]["scheduled_utc"]) == row.get("kickoff_utc")
            and row.get("kickoff_utc")]
    if len(hits) != 1:
        return {"status": "No unique sealed match for these sides and exact kickoff."}
    event = hits[0]
    probs = row["market"]["provider_percent"]
    models = {}
    for model, result in event["payload"]["models"].items():
        local = {side: result["p"][side.title()] * 100 for side in OUTCOMES}
        models[model] = {"local_percent": local, "external_minus_local_pp":
                         {s: probs[s] - local[s] for s in OUTCOMES} if probs else None}
    witnesses={}
    try:
        from common import protocol, GAMES, LABELS, TOL
        from diagnostics import score_grid
        config=protocol()["model"]
        for model in GAMES:
            h,a=event["payload"]["rates"]["dynamic_poisson" if model=="dynamic_dc" else model]
            _,p,_,_=score_grid(h,a,config["rho"] if model=="dynamic_dc" else 0,config)
            delta=max(abs(x-event["payload"]["models"][model]["p"][k]) for k,x in zip(LABELS,p))
            witnesses[model]={"max_absolute_difference":delta,"tolerance":TOL,"passed":delta<=TOL}
    except (ImportError,OSError,ArithmeticError,KeyError,ValueError):
        witnesses["status"]="Independent score-grid witness unavailable"
    return {"status": "Matched sealed forecast", "receipt": event["hash"],"scipy":witnesses,
            "cutoff": event["payload"]["cutoff_utc"], "models": models}


def board(capture, receipt, forecasts):
    rows = []
    for decision in capture.get("decisions", []):
        row = decision["observation"]
        if "market" in row:
            rows.append({**row, "comparison": sealed_comparison(row, forecasts)})
    for held in capture.get("held",[]):
        if "preview" in held:
            rows.append({**held["preview"],"comparison":{"status":held["reason"]}})
    return {"status": capture["status"], "source_mode": capture["source_mode"], "receipt": receipt,
            "categories":capture.get("categories",[]),"restriction":capture.get("restriction"),
            "raw_sha256": capture.get("raw_sha256"), "acquired_utc": capture["acquired_utc"],
            "url": capture["url"], "rows": rows, "held": len(capture.get("held", [])),
            "remaining": capture.get("remaining"), "resets_in_seconds": capture.get("resets_in_seconds"),
            "wait_until": capture.get("wait_until"), "entity": capture.get("reported_entity") or "Fixture",
            "plans": capture.get("observed_plans", []), "more_pages": capture.get("has_more", False)}
