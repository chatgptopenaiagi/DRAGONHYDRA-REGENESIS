"""Exploratory market comparisons, version 1. Every price belongs to one source snapshot."""
from itertools import groupby

from evidence import MARKETS
from instruments import odds_market, score_model

VERSION = "market-comparison/1"
FORMULAS = {
    "implied": "1 / decimal odds",
    "overround": "sum(implied) - 1",
    "no_vig": "implied / sum(implied)",
    "fair_decimal": "1 / no_vig",
    "model_edge": "model probability - no_vig",
    "unit_return": "model probability × decimal odds - 1",
    "clv_proxy": "earlier decimal odds / later decimal odds - 1",
}


def scenario(rates, rho):
    if rates is None:
        if rho is not None:
            raise ValueError("rho requires home and away rates")
        return []
    home, away = rates
    models = [("Poisson", 0.0)]
    if rho is not None:
        models.append(("Dixon–Coles", rho))
    result = []
    for name, correction in models:
        vector = score_model(home, away, correction, max_goals=32)
        result.append(dict(name=name, origin="exploratory scenario", home_rate=home,
                           away_rate=away, rho=correction, max_goals=32,
                           probabilities=dict(zip(MARKETS["ft_1x2"], vector))))
    return result


def sealed_models(fixture, as_of, events, model):
    from evidence import utc
    matches = [event for event in events if
               event["payload"]["fixture"] == fixture["match_id"] and
               event["payload"]["league"] == fixture["competition"] and
               event["payload"]["names"] == [fixture["home"], fixture["away"]] and
               utc(event["payload"]["scheduled_utc"]) == fixture["kickoff_utc"] and
               utc(event["at"]) <= as_of]
    if len(matches) != 1:
        return [], "No unique issued forecast matched this fixture and cutoff."
    event, = matches
    payload = event["payload"]
    if model not in payload["models"]:
        raise ValueError("unknown sealed model")
    item = payload["models"][model]
    return [dict(name=model, origin="sealed prospective input", receipt=event["hash"],
                 forecast_id=item["forecast_id"], issued_utc=event["at"], cutoff_utc=payload["cutoff_utc"],
                 decision=item["decision"], probabilities=item["p"])], None


def latest(rows, cutoff):
    eligible = [r for r in rows if r["observed_utc"] <= cutoff]
    if not eligible:
        return {}
    when = max(r["observed_utc"] for r in eligible)
    return {r["selection"]: r for r in eligible if r["observed_utc"] == when}


def compare(fixture, rows, market, as_of=None, entry_at=None, models=(), clock="pre-kickoff"):
    outcomes = MARKETS[market]
    kickoff = fixture["kickoff_utc"]
    selected = [r for r in rows if r["match_id"] == fixture["match_id"] and r["market"] == market]
    if clock == "pre-kickoff":
        cutoff = min(as_of or kickoff, kickoff)
        selected = [r for r in selected if r["observed_utc"] < kickoff]
    elif clock == "retrospective":
        if entry_at:
            raise ValueError("closing-line proxies require the pre-kickoff clock")
        cutoff = as_of or max((r["observed_utc"] for r in rows if r["match_id"] == fixture["match_id"]), default=kickoff)
    else:
        raise ValueError("unknown comparison clock")
    if entry_at and entry_at >= cutoff:
        raise ValueError("entry cutoff must precede the effective comparison cutoff")
    if models and market != "ft_1x2":
        raise ValueError("score-model comparisons apply to ft_1x2")
    selected = [r for r in selected if r["observed_utc"] <= cutoff]
    books = []
    for name, group in groupby(sorted(selected, key=lambda r: r["bookmaker"]), key=lambda r: r["bookmaker"]):
        history = list(group)
        snapshot = latest(history, cutoff)
        entry = latest(history, entry_at) if entry_at else {}
        values = {s: float(r["decimal_odds"]) for s, r in snapshot.items() if r["availability"] == "open"}
        complete = set(values) == set(outcomes)
        fair, margin = {}, None
        if complete:
            probs, margin = odds_market([values[s] for s in outcomes])
            fair = dict(zip(outcomes, probs))
        selections = []
        for side in outcomes:
            obs = snapshot.get(side)
            price = values.get(side)
            earlier = entry.get(side)
            proxy = None
            if price and earlier and earlier["availability"] == "open" and earlier["observed_utc"] < obs["observed_utc"]:
                proxy = float(earlier["decimal_odds"]) / price - 1
            metrics = {m["name"]: dict(probability=m["probabilities"][side],
                       model_edge=m["probabilities"][side] - fair[side] if complete else None,
                       unit_return=m["probabilities"][side] * price - 1 if price else None) for m in models}
            selections.append(dict(selection=side, observation=obs, earlier_observation=earlier,
                                   implied=1 / price if price else None, no_vig=fair.get(side),
                                   fair_decimal=1 / fair[side] if complete else None, clv_proxy=proxy,
                                   models=metrics))
        books.append(dict(bookmaker=name, observed_utc=next(iter(snapshot.values()))["observed_utc"],
                          status="complete" if complete else "incomplete", overround=margin, selections=selections))
    return dict(instrument=VERSION, classification="exploratory comparison", fixture=fixture, market=market,
                clock=clock, as_of=cutoff, entry_at=entry_at, models=list(models), bookmakers=books, formulas=FORMULAS,
                limitations=[
                    "Snapshots use supplied observation clocks. Prices may have changed between observations.",
                    "Proportional margin removal assumes a common scaling across all selections.",
                    "The closing-line proxy compares distinct observed snapshots. The actual close is unknown.",
                    "Model edges and unit returns depend on the input probabilities. Sampling uncertainty is unestimated."])
