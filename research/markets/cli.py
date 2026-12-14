"""Offline odds research commands. Paths supplied by the operator are relative to the caller."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD_FILE = HERE / "DISTRIBUTION.json"
BUILD = json.loads(BUILD_FILE.read_bytes()) if BUILD_FILE.is_file() else None
sys.path[:0] = [str(HERE)] if BUILD else [str(HERE), str(ROOT)]
from evidence import KINDS, MARKETS, edition, import_file, replay, utc
from calculations import compare, scenario, sealed_models
import movement

SAMPLE = HERE / "fixtures" / "market-day.csv"
SAMPLE_SOURCE = "DragonHydra synthetic market day"
SAMPLE_RIGHTS = "Project-authored synthetic fixture; research and redistribution permitted"
SAMPLE_RECEIPT = "8db2a9eadd9bc7639748e4b5f8b555b0d84a9488cf41b885fdc30715bda34b4d"
IDENTITY = ("match_id", "competition", "home", "away", "kickoff_utc")


def load(args):
    if args.edition:
        return replay(args.edition, args.expect)
    sample = edition(SAMPLE.read_bytes(), "csv", SAMPLE_SOURCE, SAMPLE_RIGHTS, "synthetic")
    if sample[2] != SAMPLE_RECEIPT or args.expect not in (None, SAMPLE_RECEIPT):
        raise ValueError("synthetic fixture differs from its pinned replay")
    return sample


def fixtures(rows, team=None, competition=None):
    matches = {}
    for row in rows:
        if team and not any(team.casefold() in row[k].casefold() for k in ("home", "away")):
            continue
        if competition and row["competition"].casefold() != competition.casefold():
            continue
        matches[row["match_id"]] = {k: row[k] for k in IDENTITY}
    return sorted(matches.values(), key=lambda m: (m["kickoff_utc"], m["match_id"]))


def comparisons(args, meta, rows, receipt):
    matches = fixtures(rows, getattr(args, "team", None), getattr(args, "competition", None))
    if args.match_id:
        matches = [f for f in matches if f["match_id"] == args.match_id]
    if not matches:
        raise ValueError("no matching fixtures; use matches to list the edition")
    if (args.rates or args.rho is not None or args.entry_at) and not args.match_id:
        raise ValueError("select --match for a scenario or earlier price comparison")
    scenarios = scenario(args.rates, args.rho)
    if (scenarios or args.sealed_model) and args.market not in ("ft_1x2", None):
        raise ValueError("score-model comparisons apply to ft_1x2")
    tip, events = None, []
    if args.sealed_model:
        from prospective import read_forecasts
        tip, events = read_forecasts()
    by_match = defaultdict(list)
    for r in rows:
        by_match[r["match_id"]].append(r)
    panels = []
    for fixture in matches:
        models, seal_status = list(scenarios), None
        if args.sealed_model:
            cutoff = min(args.before or args.as_of or fixture["kickoff_utc"], fixture["kickoff_utc"])
            visible = [e for e in events if utc(e["at"]) < args.before] if args.before else events
            sealed, reason = sealed_models(fixture, cutoff, visible, args.sealed_model)
            models.extend(sealed)
            seal_status = reason or "Matched issued forecast"
        match_rows = by_match[fixture["match_id"]]
        markets = [args.market] if args.market else sorted({r["market"] for r in match_rows})
        if args.instrument_version == "1" and args.before:
            raise ValueError("--before requires comparison version 2")
        instrument = compare if args.instrument_version == "1" else movement.compare
        opts = {"before": args.before} if args.instrument_version == "2" else {}
        boards = [instrument(fixture, match_rows, market, args.as_of, args.entry_at,
                             models if market == "ft_1x2" else (), args.clock, **opts) for market in markets]
        panels.append((fixture, boards, seal_status))
    if args.action == "explore":
        from viewer import render, save_report
        save_report(args.output, render(meta, receipt, panels))
        return dict(report=str(args.output.resolve()), receipt=receipt, matches=len(panels))
    output = dict(receipt=receipt, provenance=meta, comparison=panels[0][1][0])
    if tip:
        output.update(ledger=tip, sealed_match_status=panels[0][2])
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    if BUILD:
        parser.add_argument("--version", action="version", version=f'{BUILD["tag"]} ({BUILD["commit"]})')
    sub = parser.add_subparsers(dest="action", required=True)
    if not BUILD:
        verify = sub.add_parser("verify", help="run the full portable offline suite")
        verify.add_argument("--report-dir", type=Path, help="also save a dated Markdown report")
    sub.add_parser("self-check", help="verify the bundled market fixture and comparison reference values")
    ingest = sub.add_parser("import", help="publish a verified immutable local edition")
    ingest.add_argument("input", type=Path)
    ingest.add_argument("--source", required=True)
    ingest.add_argument("--rights", required=True, help="permission or license basis for these bytes")
    ingest.add_argument("--kind", choices=KINDS, required=True)
    demo = sub.add_parser("demo", help="import the supplied synthetic market day")
    for p in (ingest, demo):
        p.add_argument("--library", type=Path, required=True)
    queries = {}
    for name in ("replay", "matches", "quotes", "compare", "explore"):
        q = queries[name] = sub.add_parser(name)
        q.add_argument("edition", nargs="?", type=Path, help="SQLite edition (default: frozen synthetic fixture)")
        q.add_argument("--expect", help="externally recorded edition receipt")
    queries["matches"].add_argument("--team")
    queries["matches"].add_argument("--competition")
    quotes = queries["quotes"]
    quotes.add_argument("--match", dest="match_id")
    quotes.add_argument("--market", choices=MARKETS)
    quotes.add_argument("--bookmaker")
    quotes.add_argument("--as-of", type=utc)
    for action in ("compare", "explore"):
        comparison = queries[action]
        comparison.add_argument("--match", dest="match_id", required=action == "compare")
        comparison.add_argument("--market", choices=MARKETS, default="ft_1x2" if action == "compare" else None)
        cutoffs = comparison.add_mutually_exclusive_group()
        cutoffs.add_argument("--as-of", type=utc, help="include snapshots at this observation time")
        cutoffs.add_argument("--before", type=utc, help="use only snapshots strictly before this observation time")
        comparison.add_argument("--instrument-version", choices=("1", "2"), default="2")
        comparison.add_argument("--clock", choices=("pre-kickoff", "retrospective"), default="pre-kickoff")
        comparison.add_argument("--entry-at", type=utc)
        comparison.add_argument("--rates", nargs=2, type=float, metavar=("HOME", "AWAY"))
        comparison.add_argument("--rho", type=float)
        comparison.set_defaults(sealed_model=None)
        if not BUILD:
            comparison.add_argument("--sealed-model", choices=("static_poisson", "dynamic_poisson", "dynamic_dc",
                                    "elo", "davidson", "uniform", "ensemble", "frequency", "bayes_team", "monte_carlo"))
    queries["explore"].add_argument("--output", type=Path, required=True)
    queries["explore"].add_argument("--team")
    queries["explore"].add_argument("--competition")
    args = parser.parse_args(argv)
    if args.action == "self-check":
        from math import isclose
        data = main(["compare", "--match", "harbour-vale"])
        board = data["comparison"]
        north = next(b for b in board["bookmakers"] if b["bookmaker"] == "North Book")
        home = north["selections"][0]
        if (data["receipt"] != SAMPLE_RECEIPT or not isclose(home["movement"]["implied_change_pp"], 100/12)
                or not isclose(home["no_vig"], 14/29) or board["cross_book"]["Home"]["best_decimal"] != "2.1"):
            raise ValueError("synthetic market reference differs")
        return dict(status="pass", instrument=movement.VERSION, receipt=data["receipt"], build=BUILD)
    if args.action == "verify":
        from verification import run
        return run(args.report_dir)
    if args.action == "import":
        return import_file(args.input, args.library, args.source, args.rights, args.kind)
    if args.action == "demo":
        return import_file(SAMPLE, args.library, SAMPLE_SOURCE, SAMPLE_RIGHTS, "synthetic", SAMPLE_RECEIPT)
    meta, rows, receipt = load(args)
    output = dict(receipt=receipt, provenance=meta, observations=len(rows))
    if args.action == "matches":
        output["matches"] = fixtures(rows, args.team, args.competition)
    if args.action == "quotes":
        output["quotes"] = [r for r in rows if all(
            v is None or r[k] == v for k, v in (("match_id", args.match_id), ("bookmaker", args.bookmaker),
                                                  ("market", args.market))) and
            (args.as_of is None or r["observed_utc"] <= args.as_of)]
    if args.action in ("compare", "explore"):
        return comparisons(args, meta, rows, receipt)
    return output


def entrypoint():
    try:
        if getattr(sys, "frozen", False) and len(sys.argv) == 1:
            import tempfile
            import webbrowser
            path = Path(tempfile.mkdtemp(prefix="DragonHydra-Market-")) / "market-day.html"
            main(["explore", "--output", str(path)])
            print(f"Offline report: {path}")
            webbrowser.open(path.as_uri())
            return
        result = main()
        if isinstance(result, int):
            raise SystemExit(result)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (ValueError, KeyError, OSError, OverflowError, csv.Error, sqlite3.Error) as exc:
        sys.exit(f"Market Observatory: {exc}")


if __name__ == "__main__":
    entrypoint()
