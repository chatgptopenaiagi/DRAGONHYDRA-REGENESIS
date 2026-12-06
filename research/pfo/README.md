# Prospective Forecast Observatory

DHR-PFO-001 follows the German Bundesliga and 2. Bundesliga in the 2026–27 season. Use the native viewer to inspect fixtures, sealed forecasts, evidence, outcome revisions and performance. It reads a verified snapshot and releases the SQLite transaction before awaiting input. **Refresh local receipts** reads the ledger again without contacting a provider.

```powershell
Set-Location -LiteralPath 'C:\xampp\DRAGONHYDRA-REGENESIS'
.\Prospective.ps1 gui
.\Prospective.ps1 show
.\Prospective.ps1 cycle
.\Prospective.ps1 verify
.\Prospective.ps1 export
.\Prospective.ps1 test
.\Prospective.ps1 oracles
.\Prospective.ps1 gui-smoke
```

**cycle** is the foreground operational command. It acquires each registered competition once, reconciles changed outcomes and issues eligible first forecasts. Use it ahead of a matchday and again after games finish. **capture -League bl1**, **issue** and **reconcile** run individual stages. Offline issuance is possible with a qualifying live capture less than six hours old. Verify, export, show and the viewer run offline. Export prints a read-only JSON view; individual forecast records and eventual truth remain separate. A network failure is reported with a nonzero cycle exit, including when another league succeeds.

For manual intake, run `.\Prospective.ps1 import -League bl1 -InputFile 'D:\imports\openligadb-season.json'` with your own authorized season file. Its acquisition time is the time the app reads it. Manual imports enter a separate shadow stream. The original source documents and both first capture hashes are in SOURCES.json. The protocol is pinned at `a7a705a3a444ca1f5d13098a9f470bc7e6b8a8f1`. Its statement of the primary endpoints, window, thresholds and exclusions precedes acquisition and issuance.

## First issue

On 6 December 2026 at 18:23:00–18:23:01 UTC, the engine issued the first 18 fixture bundles. Each contains ten individually identified outcome-keyed forecasts. There were 107 eligible prior results in the Bundesliga snapshot and 126 in the 2. Bundesliga snapshot. Each snapshot contained 306 source-listed fixtures. Earliest scheduled kickoff was 11 December at 17:30 UTC, 119.116 hours after issuance. The ensemble gate predicted on five fixtures and abstained on 13. All 18 probability forecasts count in the primary paired comparison when eligible truth arrives.

| Cohort | Fixtures issued | Ensemble predict | Ensemble abstain | Outcomes scored at first seal |
| --- | ---: | ---: | ---: | ---: |
| Bundesliga | 9 | 2 | 7 | 0 |
| 2. Bundesliga | 9 | 3 | 6 | 0 |

For DSC Arminia Bielefeld versus 1. FC Kaiserslautern, the ensemble assigned Home 44.45%, Draw 26.79%, Away 28.76%. Its components differed by 0.1223 in total variation, above the 0.12 gate. The issued decision was **abstain**. No accuracy, calibration or loss estimate exists for this observation yet.

## Evidence and integrity

The SQLite database in `live/observatory.sqlite3` holds exact response bytes keyed by SHA-256, observation events, forecast bundles and eventual outcome revisions. Each event binds its content, identity, UTC time, sequence and predecessor. Unique fixture keys prevent duplicate primary issuance. Reconciliation references the original forecast, evidence observation and previous revision. Integrity verification recomputes each forecast from the latest eligible source at its recorded cutoff. SQLite transactions and triggers protect ordinary writes. The initial local Git checkpoint pins a prefix, and later mutating commands save local prefix checkpoints. A host owner able to replace files and local history can rewrite local evidence. No external party witnessed or certified these times.

Daily source revisions never overwrite issued probabilities. A change to sides or kickoff, or disappearance from a valid full season capture, permanently voids that primary comparison. A changed regular-time score produces a new linked revision. A withdrawn or ambiguous final is withheld. Pending reconciliation also withholds earlier truth from current metrics. Future captures after the locked observation window cannot change the confirmed comparison. League IDs, result type, score numerics, timezone offsets, warm-up history, play before kickoff and observation ordering are checked explicitly. Last-update fields lacking verified publication semantics remain raw source claims.

Data from OpenLigaDB (www.openligadb.de), licensed under ODbL 1.0. API sources and field coverage are listed in SOURCES.json. The primary models do not use injuries, xG, squad or market data. No provider credentials are needed. [OpenLigaDB API](https://api.openligadb.de/index.html) · [Data license](https://www.openligadb.de/en/license) · [API terms](https://www.openligadb.de/en/terms-of-use)

## Models and evaluation

Every issuance contains uniform, smoothed historical frequency, Elo with constant draw, Davidson, static Poisson, recency-weighted Poisson, recency-weighted Dixon–Coles, a team-conditioned Dirichlet posterior predictive, seeded Poisson Monte Carlo and the two-component ensemble. Parameters, home advantage, cold-start priors, tie policy, bounded correlation, time decay, score tail tolerance and the 10,000-draw seed rule are in protocol.json. The league-frequency baseline adds one observation per outcome. Simultaneous games share pre-batch Elo ratings. The simulator seed depends on eligible training rows and fixture identity. An unrelated future score cannot change its random path. Reused score-grid and draw functions are included in the implementation fingerprint. Previous challenger models retain experimental status.

Two confirmatory comparisons use paired ensemble minus frequency log loss. The gate requires at least 100 scored pairs and 12 scored weeks in **each** league, 80% issuance coverage, 90% score ascertainment, a difference at most −0.01 and an upper paired 97.5% interval below zero. Intervals use 2,000 four-calendar-week circular block resamples. Both leagues must pass at the June 15, 2027 UTC lock, followed by independent as-issued replication. Teams share schedules and conditions; competition cohorts are disjoint and statistical independence is unproven. No model or policy has earned promotion.

The JSON view includes Brier, natural log loss, argmax accuracy, outcome reliability bins with counts, top-probability bins, observed-month changes, paired loss intervals, and entropy-ranked risk versus coverage. Accepted and rejected subsets carry their own same-fixture baseline comparison. Coverage tracks all known due or already-issued fixture identities. Unobserved fixtures are unknowable; missed observed fixtures remain in the denominator. The number of all observed in-window IDs is reported separately. Empty cohorts use null for unavailable scores. The preregistered exploratory question connects schedule instability and later forecast calibration. Testing that question requires fresh validation.

## Optional instruments and operations

The Python CPU kernel depends only on the standard library and local pinned project code. The optional oracles independently check Poisson/DC probabilities against SciPy Skellam, R's Poisson mass function and GNU Octave's log-gamma grid. The native Tk dashboard was exercised on Windows. The separate Godot reader displays the verified, offline JSON projection and allows changing fixture and model. Run `C:\Python315\python.exe -I -B research/pfo/godot_probe.py check` for the headless control test, or replace `check` with `show` for the optional window. Real Godot GPU rendering and export remain unmeasured. No editor or server is required.

SQLite provides atomic local receipts and keyed joins. A disposable Parquet export was verified cell for cell using existing Anaconda PyArrow. The two measured read paths include different work; the small warm sample supplies no system-wide performance ranking. DuckDB was unavailable in the checked reference/base environments and PATH. PostgreSQL 18 and SQL Server 2022 remain potential concurrent history/reporting stores. Their previous discovery records do not establish current least-privilege integration. Database system time cannot substitute for application acquisition or source publication time. No server, schema or installation changed. Rust, jamovi and Scilab were not independently exercised. CUDA acceleration was unnecessary at this workload.

Windows Task Scheduler help confirms support for a schedule and foreground command. A future user-approved job could invoke the exact **cycle** command, with the project as its working directory and overlapping runs disabled. This milestone registers no scheduled job or background service. Future scores require a later manual or separately authorized acquisition.
