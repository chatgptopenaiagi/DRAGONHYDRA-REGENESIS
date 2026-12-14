"""Exploratory comparison v2, extending the frozen v1 snapshot calculations."""
from collections import defaultdict
from decimal import Decimal

from calculations import compare as compare_v1
from evidence import MARKETS

VERSION = "market-comparison/2"

# Field names in each input path refer to the current bookmaker, selection or model in the report.
METHODS = {
    "implied": ("1 / d", "observation.decimal_odds (d)"),
    "overround": ("S - 1, S = sum(1 / d) for every selection", "complete bookmaker snapshot"),
    "no_vig": ("(1 / d) / S", "observation.decimal_odds, complete bookmaker snapshot"),
    "fair_decimal": ("1 / no_vig", "no_vig"),
    "model_edge": ("p - no_vig", "models.probabilities[selection] (p), no_vig"),
    "unit_return": ("p * d - 1", "models.probabilities[selection] (p), observation.decimal_odds (d)"),
    "decimal_change": ("b - a", "earlier_observation.decimal_odds (a), observation.decimal_odds (b)"),
    "absolute_change": ("abs(b - a)", "earlier_observation.decimal_odds (a), observation.decimal_odds (b)"),
    "percent_change": ("100 * (b - a) / a", "earlier_observation.decimal_odds (a), observation.decimal_odds (b)"),
    "implied_change_pp": ("100 * (1/b - 1/a)", "earlier_observation.decimal_odds (a), observation.decimal_odds (b)"),
    "observed_price_ratio": ("a / b - 1 (also returned as clv_proxy)", "earlier_observation.decimal_odds (a), observation.decimal_odds (b)"),
    "best_decimal": ("max(d), retaining all ties", "open observations for this selection across bookmakers"),
    "spread_decimal": ("max(d) - min(d) for at least two open prices", "open observations for this selection across bookmakers"),
    "overround_gap_pp": ("100 * (overround - lowest complete overround), with at least two complete books", "bookmakers.overround"),
    "Poisson": ("P(h,a) = Pois(h; home_rate) * Pois(a; away_rate). Sum and normalize grid cells for Home, Draw and Away.",
                "models.home_rate, models.away_rate, models.max_goals"),
    "Dixon–Coles": ("Multiply independent Poisson cells 00,01,10,11 by 1-h*a*rho, 1+h*rho, 1+a*rho, 1-rho "
                    "(h and a are rates). Sum and normalize the corrected grid for Home, Draw and Away.",
                    "models.home_rate, models.away_rate, models.rho, models.max_goals"),
    "sealed_input": ("Read the original labeled probabilities from the verified forecast event.",
                     "models.forecast_id, models.receipt, models.issued_utc, models.cutoff_utc"),
}


def movement(earlier, later):
    if not earlier or not later or any(r["availability"] != "open" for r in (earlier, later)):
        return None
    if earlier["observed_utc"] >= later["observed_utc"]:
        return None
    old, new = (Decimal(r["decimal_odds"]) for r in (earlier, later))
    return dict(decimal_change=float(new - old), absolute_change=float(abs(new - old)),
                percent_change=float(100 * (new - old) / old),
                implied_change_pp=float(100 * (1 / new - 1 / old)),
                observed_price_ratio=float(old / new - 1))


def cross_book(books, outcomes):
    complete = [b["overround"] for b in books if b["overround"] is not None]
    for book in books:
        margin = book["overround"]
        book["overround_gap_pp"] = 100 * (margin - min(complete)) if margin is not None and len(complete) >= 2 else None
    result = {}
    for index, side in enumerate(outcomes):
        prices = {}
        for book in books:
            obs = book["selections"][index]["observation"]
            if obs and obs["availability"] == "open":
                prices[book["bookmaker"]] = Decimal(obs["decimal_odds"])
        best = max(prices.values(), default=None)
        result[side] = dict(open_books=len(prices), best_decimal=str(best) if best is not None else None,
                            bookmakers=sorted(b for b, p in prices.items() if p == best),
                            spread_decimal=float(best - min(prices.values())) if len(prices) >= 2 else None)
    return result


def compare(fixture, rows, market, as_of=None, entry_at=None, models=(), clock="pre-kickoff", before=None):
    if before and as_of:
        raise ValueError("choose a strict or inclusive observation cutoff")
    eligible = [r for r in rows if r["observed_utc"] < before] if before else rows
    board = compare_v1(fixture, eligible, market, before or as_of, entry_at, models, clock)
    board.update(instrument=VERSION, requested_cutoff=before or as_of,
                 cutoff_boundary="exclusive" if before else "inclusive (kickoff always excluded for pre-kickoff)",
                 reference="entry cutoff" if entry_at else "preceding recorded snapshot",
                 closing_line={"status": "unverified", "decimal_odds": None,
                               "reason": "The input has no independently identified bookmaker closing line."})
    history = defaultdict(lambda: defaultdict(dict))
    for r in eligible:
        if r["match_id"] == fixture["match_id"] and r["market"] == market and r["observed_utc"] <= board["as_of"]:
            history[r["bookmaker"]][r["observed_utc"]][r["selection"]] = r
    for book in board["bookmakers"]:
        snapshots = history[book["bookmaker"]]
        previous = max((t for t in snapshots if t < book["observed_utc"]), default=None)
        for item in book["selections"]:
            if entry_at is None and clock == "pre-kickoff":
                item["earlier_observation"] = snapshots.get(previous, {}).get(item["selection"])
            item["movement"] = movement(item["earlier_observation"], item["observation"])
            item["clv_proxy"] = item["movement"]["observed_price_ratio"] if item["movement"] else None
    board["cross_book"] = cross_book(board["bookmakers"], MARKETS[market])
    board["methods"] = {name: dict(version=VERSION, formula=formula, inputs=inputs)
                        for name, (formula, inputs) in METHODS.items()}
    return board
