"""Self-contained read-only market report. All scientific values come from the Python instruments."""
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import tempfile

from evidence import MARKETS

HERE = Path(__file__).resolve().parent
NAMES = {"ft_1x2": "Full-time result", "ft_ou_2.5": "Total goals · 2.5", "ft_btts": "Both teams to score"}


def save_report(path, html):
    if path.suffix.lower() != ".html":
        raise ValueError("report output requires an .html filename")
    data = html.encode("utf-8")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        pending = Path(handle.name)
    try:
        pending.write_bytes(data)
        try:
            os.link(pending, path)
        except FileExistsError:
            if path.read_bytes() != data:
                raise ValueError("report path contains a different file; choose a new output name") from None
    finally:
        pending.unlink(missing_ok=True)


def h(value):
    return escape(str(value), quote=True)


def pct(value):
    return "—" if value is None else f"{100 * value:.2f}%"


def points(value):
    return "—" if value is None else f"{100 * value:+.2f} pp"


def meter(p):
    return f'<meter min="0" max="1" value="{p}">{pct(p)}</meter>'


def book_cell(selection, best=False):
    obs = selection["observation"]
    if obs is None:
        return "<td>Missing</td>"
    if obs["availability"] != "open":
        return f'<td>{h(obs["availability"].capitalize())}<small>Recorded price {h(obs["decimal_odds"] or "—")}</small></td>'
    prob = selection["no_vig"]
    sub = "Partial market" if prob is None else pct(prob) + " no-vig" + meter(prob)
    change = selection.get("movement")
    trend = ""
    if change:
        trend = (f'<small>From {h(selection["earlier_observation"]["decimal_odds"])} · '
                 f'{change["percent_change"]:+.2f}%</small>')
    badge = '<small><strong>Best observed</strong></small>' if best else ""
    return f'<td><b>{h(obs["decimal_odds"])}</b>{badge}<small>{sub}</small>{trend}</td>'


def market_card(c):
    books, models = c["bookmakers"], c["models"]
    heading = f'<h3>{NAMES[c["market"]]}</h3>'
    enhanced = "cross_book" in c
    if enhanced:
        heading += (f'<p><code>{h(c["instrument"])}</code> · Latest eligible snapshot per bookmaker. '
                    'The bookmaker closing line is unverified.</p>')
    if not books and not models:
        return heading + "<p>No bookmaker snapshot was observable by this cutoff.</p>"
    header = ["<th>Selection</th>"]
    for book in books:
        info = "Incomplete" if book["overround"] is None else pct(book["overround"]) + " overround"
        gap = book.get("overround_gap_pp")
        if gap is not None:
            info += f" · {gap:+.2f} pp vs lowest"
        observed = book["observed_utc"].replace(".000000Z", "Z")
        header.append(f'<th>{h(book["bookmaker"])}<small>{info}</small><small>{h(observed)}</small></th>')
    for model in models:
        inputs = (f'<small>λ {model["home_rate"]:g} / {model["away_rate"]:g} · ρ {model["rho"]:g}</small>'
                  if "home_rate" in model else f'<small>{h(model["decision"])}</small>')
        header.append(f'<th>{h(model["name"])}<small>{h(model["origin"])}</small>{inputs}</th>')
    rows = []
    for i, side in enumerate(MARKETS[c["market"]]):
        cells = [f'<th scope="row">{side}</th>']
        winners = c["cross_book"][side]["bookmakers"] if enhanced else []
        cells.extend(book_cell(book["selections"][i], book["bookmaker"] in winners) for book in books)
        for model in models:
            p = model["probabilities"][side]
            cells.append(f'<td class="model"><b>{pct(p)}</b>{meter(p)}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    table = ('<div class="scroll"><table><thead><tr>' + "".join(header) + "</tr></thead><tbody>" +
             "".join(rows) + "</tbody></table></div>")
    details = []
    if enhanced:
        movements = []
        for book in books:
            for item in book["selections"]:
                change = item["movement"]
                if change is None:
                    continue
                old, new = item["earlier_observation"], item["observation"]
                cells = (h(book["bookmaker"]), item["selection"],
                         h(old["decimal_odds"]) + "<small>" + h(old["observed_utc"]) + "</small>",
                         h(new["decimal_odds"]) + "<small>" + h(new["observed_utc"]) + "</small>",
                         f'{change["decimal_change"]:+.8f}'.rstrip("0").rstrip("."),
                         f'{change["percent_change"]:+.2f}%', f'{change["implied_change_pp"]:+.2f} pp',
                         pct(change["observed_price_ratio"]))
                movements.append("<tr>" + "".join(f"<td>{v}</td>" for v in cells) + "</tr>")
        table += ('<details><summary>Movement between recorded observations</summary>'
                  f'<p>Earlier reference · {h(c["reference"])}. Both endpoints require an open quote.</p>')
        if movements:
            table += ('<div class="scroll"><table><tr><th>Bookmaker</th><th>Selection</th><th>Earlier</th>'
                      '<th>Later</th><th>Price change</th><th>Change %</th><th>Implied change</th>'
                      '<th>Earlier / later − 1</th></tr>' + "".join(movements) + "</table></div>")
        else:
            table += "<p>No eligible pair of open observations.</p>"
        table += "</details>"
    for book in books:
        detail_rows = []
        for s in book["selections"]:
            model_details = " · ".join(f'{h(name)} Δ {points(m["model_edge"])} / return {pct(m["unit_return"])}'
                                     for name, m in s["models"].items())
            fair = s["fair_decimal"]
            detail_rows.append("<tr>" + "".join(f"<td>{value}</td>" for value in
                (s["selection"], pct(s["implied"]), "—" if fair is None else f"{fair:.4f}",
                 pct(s["clv_proxy"]), model_details or "—")) + "</tr>")
        details.append(f'<h4>{h(book["bookmaker"])}</h4><p>Observed {h(book["observed_utc"])}</p>'
                       '<div class="scroll"><table><tr><th>Selection</th><th>Implied</th><th>Fair decimal</th>' +
                       ('<th>Observed price ratio</th>' if enhanced else '<th>Closing proxy</th>') +
                       '<th>Model edge / unit return</th></tr>' +
                       "".join(detail_rows) + "</table></div>")
    inputs = h(json.dumps(c, ensure_ascii=False, indent=2))
    return (heading + table + '<details><summary>Calculations and source records</summary>' + "".join(details) +
            '<details><summary>Exact inputs, formulas and observation hashes</summary><pre>' + inputs +
            "</pre></details></details>")


def render(meta, receipt, panels):
    links, sections = [], []
    for i, (fixture, boards, seal_status) in enumerate(panels):
        names = h(fixture["home"]) + " vs " + h(fixture["away"])
        competition, kickoff = h(fixture["competition"]), h(fixture["kickoff_utc"])
        links.append(f'<a href="#match-{i}" data-id="{h(fixture["match_id"])}"><strong>{names}</strong>'
                     f'<small>{competition} · {kickoff[:10]}</small></a>')
        sections.append(f'<section id="match-{i}"><p class="kicker">{competition} · {h(fixture["match_id"])}</p>'
                        f'<h2>{names}</h2><p>Kickoff {kickoff} · {h(boards[0]["clock"])} clock · '
                        f'comparison cutoff {h(boards[0]["as_of"])}</p>' +
                        (f"<p>{h(seal_status)}</p>" if seal_status else "") +
                        "".join(market_card(c) for c in boards) + "</section>")
    style = (HERE / "viewer.css").read_text(encoding="utf-8")
    script = (HERE / "viewer.js").read_text(encoding="utf-8")
    script_hash = b64encode(sha256(script.encode()).digest()).decode()
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{script_hash}'; base-uri 'none'; form-action 'none'">
<title>DragonHydra · Market Observatory</title><style>{style}</style></head>
<body><header><div>DRAGONHYDRA</div><h1>Market Observatory</h1>
<p>Exploratory comparison · {h(meta["kind"])} evidence · {len(panels)} {"fixture" if len(panels) == 1 else "fixtures"}</p></header>
<main><aside><label for="filter">Find a match</label><input id="filter" type="search" placeholder="Team, competition or match ID">
<nav aria-label="Fixtures">{"".join(links)}</nav><p id="empty" hidden>No matching fixtures.</p></aside>
<article>{"".join(sections)}</article></main>
<footer><h3>Edition provenance</h3><p>{h(meta["source"])} · {h(meta["rights"])}</p>
<p>Source SHA-256 <code>{h(meta["source_sha256"])}</code><br>Edition receipt <code>{h(receipt)}</code></p>
<p>Prices reflect the supplied observation clocks. Model probabilities depend on the displayed inputs.
The closing proxy uses the last eligible recorded snapshot. Actual closing prices and realized returns are unknown.</p></footer>
<script>{script}</script></body></html>'''
