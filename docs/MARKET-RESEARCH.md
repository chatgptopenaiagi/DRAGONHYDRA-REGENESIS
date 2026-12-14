# Offline market research

Start with the included synthetic match day or bring a local export. Market editions contain their source bytes and can be copied to another workstation. The PowerShell launcher and the Python CLI use the standard library. The HTML report opens directly from disk.

## Try the included match day

Run from the repository root in PowerShell. These commands create an edition and an HTML report under the ignored `.tmp` directory. Open the HTML file in a browser to inspect it.

```powershell
$edition = .\MarketObservatory.ps1 demo --library .tmp/market-editions | ConvertFrom-Json
.\MarketObservatory.ps1 replay $edition.path --expect $edition.receipt
.\MarketObservatory.ps1 matches $edition.path --team Vale
.\MarketObservatory.ps1 quotes $edition.path --match harbour-vale --bookmaker "North Book" --as-of 2026-03-14T10:00:00Z
.\MarketObservatory.ps1 explore $edition.path --output .tmp/market-day-overview.html
.\MarketObservatory.ps1 explore $edition.path --match harbour-vale --rates 1.4 1.1 --rho -0.05 --entry-at 2026-03-14T10:00:00Z --output .tmp/harbour-scenario.html
```

`matches`, `quotes`, `compare` and `explore` use the pinned fixture when you omit the edition path. A browser report includes the data it displays, including provenance. Its output parent directory must exist. Use another filename for a different report.

```sh
python3 -I -B -X utf8 research/markets/cli.py compare --match harbour-vale --rates 1.4 1.1 --rho -0.05
python3 -I -B -X utf8 research/markets/cli.py verify
```

The direct Python entry point accepts the same arguments on Windows and POSIX. Windows acceptance used Python 3.14.6 and 3.15.2. A Linux runtime was outside this acceptance. SQLite **source** imports need a Python build with `sqlite3.Connection.deserialize` and SQLite table-list support. Edition and HTML publication use a same-filesystem hard link for atomic creation. A local NTFS or hard-link-capable POSIX filesystem is suitable. The native SQL/WPF application has its own Windows prerequisites. [Native application guide](../optional/odds-observatory/README.md)

## Import a personal or historical export

```powershell
$edition = .\MarketObservatory.ps1 import .\my-prices.csv --source "My match-day log" --rights "Personal observations recorded for local research" --kind personal --library .tmp/market-editions | ConvertFrom-Json
.\MarketObservatory.ps1 replay $edition.path --expect $edition.receipt
.\MarketObservatory.ps1 matches $edition.path --competition "Example League"
```

Supply the actual source and permission basis. Valid kinds are `personal`, `historical` and `synthetic`. One edition represents one supplied source file and its declared rights. The adapters read local bytes. A rights declaration records the operator's basis for using the file. The included fixture was authored for this project. Provider credentials and provider terms stay in their respective acquisition workflows. For a licensed archive, retain the original restrictions on copies and generated reports.

| Columns | Representation |
|---|---|
| `match_id`, `competition`, `home`, `away`, `kickoff_utc` | Stable match key and oriented sides. All rows for one key must agree. |
| `bookmaker`, `market`, `selection` | Named bookmaker and exact market/outcome labels. `ft_1x2` accepts Home, Draw, Away. `ft_ou_2.5` accepts Over, Under. `ft_btts` accepts Yes, No. These refer to full-time regulation play. |
| `observed_utc` | Required snapshot observation clock supplied by the source or custodian. Replaying a historical file cannot independently establish who possessed it at that time. |
| `quoted_utc` | Optional provider price-update clock. Use null or an empty cell when unknown. It must fall at or before the observation. |
| `availability`, `decimal_odds` | `open` requires a decimal price greater than 1. `suspended` may retain a supplied price. `unavailable` requires an empty price. Missing selections remain distinguishable from either status. Up to eight decimal places and a maximum price of 100,000 are supported. |

Supply timestamps with seconds, an explicit offset and at most six fractional digits. Replay normalizes them to UTC. The immutable input retains the original representation. For an archive collected after kickoff, record the known archive observation clock, leave an unknown quote clock empty and use `compare --clock retrospective` to inspect its descriptive prices. If the observation time is unknown, the row is ineligible for this adapter.

| Adapter | File contract and record locator |
|---|---|
| UTF-8 CSV | Use the twelve named columns, in any order. The first data record is 1. Quoted cells may span physical lines. [Complete example](../research/markets/fixtures/market-day.csv) |
| UTF-8 JSON | Supply an array of objects with the same keys. The first object is 1. Decimal strings preserve source precision. Use JSON null for an absent price or quote clock. |
| SQLite | Supply a closed, standalone rollback-journal export with an ordinary `odds` table. Include `source_row INTEGER PRIMARY KEY` with positive values and the twelve columns above. TEXT works for every observation column. Replay reads the original bytes into memory and orders by `source_row`. |

Each snapshot belongs to one match, bookmaker, market and observation instant. Include all selections supplied in that snapshot. A later partial snapshot supersedes that bookmaker's earlier snapshot for the comparison. Duplicate selections or inconsistent fixture identities reject the whole import. Convert line-movement feeds with explicit snapshot semantics and preserve the original feed identifier and digest in your mapping records. The intake supports 16 MiB and 50,000 rows per edition.

## Interpret a comparison

The default instrument is `market-comparison/2`. Select `--instrument-version 1` to reproduce the first edition of the calculation and viewer. Both read the same immutable `market-observations/1` editions. The full prospective experiment keeps its original protocol and receipt hashes.

```powershell
.\MarketObservatory.ps1 compare --match harbour-vale --before 2026-03-14T15:00:00Z
.\MarketObservatory.ps1 compare --match harbour-vale --as-of 2026-03-14T15:05:00Z --entry-at 2026-03-14T10:00:00Z
```

`--before` excludes observations recorded at the specified instant. `--as-of` includes them. At each bookmaker, version 2 compares its selected pre-kickoff snapshot to the immediately preceding recorded snapshot, or to the last snapshot at or before `--entry-at` when supplied. Each endpoint must contain an open price for the named selection. A suspension breaks that comparison. Open the movement table for both recorded times and the price, percentage and implied-probability changes.

For North Book's Home price, 2.40 → 2.00 gives a signed change of −0.40, a magnitude of 0.40, a −16.67% price change and a +8.33 percentage-point change in implied mass. The earlier/later price ratio minus one is +20%. It describes two observations. The bookmaker's official closing price is unknown. Books can have different snapshot ages.

The matrix marks every tied best open price. The receipt includes the highest-minus-lowest decimal price spread for selections with at least two open bookmaker observations. A complete book's overround gap is measured in percentage points from the lowest complete overround, whenever at least two books qualify. Suspended and missing selections can leave a book with individually comparable open prices. Its market-wide margin remains undefined.

The default pre-kickoff clock selects the latest snapshot observed by the requested cutoff and strictly before kickoff. The raw `quotes` query includes later records when its own observation cutoff allows them. The explicit retrospective clock includes later archive observations. A closing-line proxy requires the pre-kickoff clock and two distinct observations.

For Harbour–Vale, North Book's late prices are 2.00, 3.50 and 4.00. Their implied masses sum to 29/28. The overround is 1/28 and proportional margin removal gives Home 14/29, Draw 8/29 and Away 7/29. Home's no-vig fair decimal is 29/14. An earlier Home quote of 2.40 produces an observed-price proxy of 2.40/2.00 − 1 = +20%. The final pre-kickoff feed update and actual execution are unknown. East Book omits Draw and South Book suspends Draw. Both retain visible evidence and withhold the full-market calculation.

`--rates HOME AWAY` evaluates independent Poisson goal counts on a 0–32 grid. Adding `--rho` evaluates a second vector using the Dixon–Coles low-score correction. These user-supplied scenarios have no fit or prospective score. The result gives each model's probability, its difference from the no-vig probability and the expected net return per unit at the displayed price. Incomplete markets can still have an individual implied mass and model-based unit return at an open price. Sampling uncertainty, liquidity, commission and realized performance are unmeasured.

To compare an issued forecast, supply `--sealed-model ensemble` or another registered prospective model. Use the ledger's full fixture key as `match_id`, its league key as `competition`, and the exact names, side order and kickoff. The reader validates the anchored ledger, enforces issuance by the cutoff, and includes the original forecast ID, gate decision and receipt. Unmatched fixtures return a reason. The resulting market comparison is always exploratory.

## Reproduce an edition and the verification report

Save the receipt returned at import. The edition filename is its SHA-256 receipt. `source_file` stores the original bytes, metadata and receipt. `observations` stores the normalized fields, source record locator and per-observation SHA-256. A changed price, byte representation or permission basis receives a new edition. A repeated import validates the existing copy. Every CLI read reparses the original source and checks all stored rows. Use `--expect` with a separately retained receipt to detect replacement. An owner with filesystem access can replace a local file.

```powershell
.\Observatory.ps1 verify
.\MarketObservatory.ps1 verify --report-dir .tmp/verification
```

The full portable command prints a Markdown report, returns a nonzero exit on failure and optionally saves a dated copy. It runs the original disagreement, Bundesliga, Dynamic Probability Lab and prospective tests and replays, the new market tests, and all 18 supplement checks. Live acquisition, external numerical engines and mirrored SQL publication have separate acceptance procedures. [Checkpoint replay](REPRODUCIBILITY.md)

## Extend the research tools

1. **New source.** Identify its owner, permitted access, clock meanings, market period and selection vocabulary. For another file layout, add a decoder to `records` in `research/markets/evidence.py`. Yield the original record locator and a complete named observation. Retain the source bytes and pass through the shared validation. Preserve unavailable values and reject ambiguous labels. Add a redistributable fixture or a declared synthetic equivalent, plus an oracle for its rows, provenance and failed imports.
2. **New instrument.** Name the baseline and give the calculation an explicit version. Define its units, eligibility and behavior on incomplete evidence. Implement it in `research/markets/calculations.py` or a sibling module, register the CLI inputs, and expose its inputs and limitations in the report. Cover a closed-form result, boundary cases and as-of behavior. Keep the existing observation and calculation versions replayable when changing their semantics.
3. **Next research.** Capture a permissioned time series with documented bookmaker update and custody clocks. Compare observed-price proxies with an independently identified close and measure coverage by bookmaker before evaluating any relationship with outcomes.
