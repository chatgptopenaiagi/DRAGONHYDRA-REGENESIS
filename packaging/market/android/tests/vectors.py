"""Generate Android parity expectations by running the tagged Python instruments offline."""
import csv
import io
import itertools
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
BASE = "3cbeaeaec821a28adf35340a6b7df5a2c45eb4f2"
sys.path[:0] = [str(ROOT / "research/markets"), str(ROOT)]
from evidence import edition, MARKETS
from cli import fixtures, SAMPLE
from movement import compare


def build():
    paths = ["instruments.py", "kernel.py", "research/markets/evidence.py", "research/markets/cli.py",
             "research/markets/calculations.py", "research/markets/movement.py", "research/markets/fixtures/market-day.csv"]
    for path in paths:
        if (ROOT / path).read_bytes() != subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT):
            raise ValueError(f"Parity oracle differs from baseline: {path}")
    sample = SAMPLE.read_bytes()
    source = list(csv.DictReader(io.StringIO(sample.decode())))
    row = source[0]
    changed = [dict(r, bookmaker=book) for book in ("A & B", 'C "D"') for r in source[:3]]
    changed += [dict(changed[0], observed_utc="2026-03-14T16:00:00+01:00", decimal_odds="100000"),
                dict(changed[3], observed_utc="2026-03-14T15:00:00.000001Z", decimal_odds="1.00000001")]
    # Exact kickoff is always ineligible, including when requested cutoff is later.
    changed += [dict(changed[0], observed_utc=row["kickoff_utc"], decimal_odds="9.99")]
    # Non-BMP versus full-width labels, near-equal prices, and a complete tied market.
    for book in ("\U0001f4d6 Desk", "\uff21 Desk"):
        changed.extend(dict(r, bookmaker=book, decimal_odds=price)
                       for r, price in zip(source[:3], ("99999.99999998", "3.17", "1.03")))
        changed.append(dict(changed[-3], observed_utc="2026-03-14T15:00:00Z", decimal_odds="99999.99999999"))
    numeric = json.loads(json.dumps(source))
    for r in numeric:
        r["decimal_odds"] = float(r["decimal_odds"]) if r["decimal_odds"] else None
    inputs = [("csv", sample.decode()), ("json", json.dumps(numeric)), ("json", json.dumps(changed))]
    matrix = []
    for fmt, raw in inputs:
        _, rows, _ = edition(raw.encode(), fmt, "Parity", "Synthetic", "synthetic")
        cases = []
        for fixture in fixtures(rows):
            matches = [r for r in rows if r["match_id"] == fixture["match_id"]]
            for market in sorted({r["market"] for r in matches}):
                times = sorted({r["observed_utc"] for r in matches if r["market"] == market} | {fixture["kickoff_utc"]})
                for cutoff, strict in [(None, False), *itertools.product(times, (False, True))]:
                    board = compare(fixture, matches, market, as_of=None if strict else cutoff, before=cutoff if strict else None)
                    for side in MARKETS[market]:
                        expected = []
                        for book in board["bookmakers"]:
                            s = next(x for x in book["selections"] if x["selection"] == side)
                            q, prev, m = s["observation"], s["earlier_observation"], s["movement"] or {}
                            expected.append(dict(book=book["bookmaker"], time=book["observed_utc"],
                                status=q["availability"] if q else "missing", record=q["source_row"] if q else None,
                                previous_record=prev["source_row"] if prev else None, implied=s["implied"],
                                overround=book["overround"], no_vig=s["no_vig"], fair_odds=s["fair_decimal"],
                                change=m.get("decimal_change"), magnitude=m.get("absolute_change"),
                                relative_pct=m.get("percent_change"), implied_change_pp=m.get("implied_change_pp"),
                                best=book["bookmaker"] in board["cross_book"][side]["bookmakers"]))
                        cases.append(dict(match=fixture["match_id"], market=market, side=side, cutoff=cutoff,
                                          strict=strict, expected=expected))
        matrix.append(dict(raw=raw, rows=len(rows), cases=cases))
    invalid = []
    invalid.extend(("json", json.dumps(data)) for data in ([row, row],
        [row, dict(row, observed_utc="2026-03-14T11:00:00+01:00")],
        *([dict(row, decimal_odds=x)] for x in (None, "0", "1", "nan", "100001", True)),
        [dict(row, observed_utc="2026-02-31T12:00:00Z")], [dict(row, quoted_utc="2026-09-10T12:00:00Z")],
        [dict(row, availability="unavailable")], [dict(row, selection="H")],
        [row,dict(source[1],away="Other")], []))
    invalid.extend([("csv", "x,x\n1,2"), ("csv", sample.decode().splitlines()[0]+'\n"oops'),
                    ("json", '[{"bookmaker":"a","bookmaker":"b"}]'), ("json", "[] trailing")])
    for fmt, bad in invalid:
        try:
            edition(bad.encode(), fmt, "Parity", "Synthetic", "synthetic")
        except (ValueError, csv.Error):
            continue
        raise ValueError("Python accepted an invalid oracle control")
    return dict(baseline=BASE, datasets=matrix, invalid=[v for _, v in invalid])


if __name__ == "__main__":
    Path(sys.argv[1]).write_bytes(json.dumps(build(), ensure_ascii=False, sort_keys=True,
                                            separators=(",", ":"), allow_nan=False).encode())
