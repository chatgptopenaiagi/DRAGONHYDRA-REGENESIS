# Global historical football intelligence

The DragonHydra Odds Observatory now opens a local historical football workspace backed by PostgreSQL 18 and SQL Server 2022. The Windows launcher was exercised and the updated window reopened for Pavel. Its XAMPP Apache instance listens on 127.0.0.1:80 while the window is open. MariaDB remained stopped.

## Physical inbox and data quality

| Measured item | Result |
|---|---:|
| Physical CSV files / ZIP files | 655 / 0 |
| Input bytes | 77,713,113 |
| Distinct source hashes and parsed datasets | 565 |
| Nonblank row occurrences across all physical copies | 281,366 |
| Observations across distinct source datasets | 251,252 |
| Unique eligible matches | 250,817 |
| Clean overlaps removed from match totals | 57 |
| Flagged observations preserved for inspection | 378 |
| Contradictory clean match keys / rejected files | 0 / 0 |
| Countries / competitions / season labels | 27 / 38 / 40 |
| Country–competition–season combinations | 785 |
| Missing CSV cells / unique matches missing half-time results | 1,145,809 / 64,386 |

Eligible match dates span 2 August 2002 through 4 December 2026. Season labels include single calendar years and split-year seasons. Completeness counts use the source's actual columns. Each parsed blank or missing marker contributes one missing cell. Missing half-time results stay blank.

Browser metadata matched a known publisher URL for 87 input paths. Another 60 extracted files matched locally attributed bytes exactly. Competition and season for the remaining 508 were inferred from division identifiers and match dates. All 655 source hashes were checked against the inbox and its private custody copy. No publisher-signed checksums were available. The inventory lists the provenance basis for each path.

Of the 378 excluded observations, 306 had duplicate headings, 58 had invalid decimal odds, five had unlabelled overflow, four lacked a valid full-time score, two had unnamed data, one had several invalid fields, one had an inconsistent half-time score and one had a contradictory half-time result label. Their recorded fields remain accessible in **Source observations**. Four Greek files used the historical team headings HT and AT. A parsing adapter recognizes them while preserving the original file bytes.

Private research use, AI-training restrictions and redistribution limits follow the publisher's stated policy. The application performs local analysis. The archive was never downloaded again and no raw records were submitted to an AI provider. [Football-Data usage policy](https://football-data.co.uk/contact.php)

## Two-engine verification

PostgreSQL and SQL Server each returned 655 file records, 565 datasets, 251,252 source observations, 250,817 normalized matches and 32,720 analytical documents. Complete typed-row comparison passed on import and on a separate deep replay of the committed edition. Each engine independently counted 373,079 home goals and 290,262 away goals. The shared content fingerprint is `c0200fe25ea5332e21b2ac40f24a5513d832cf6b870365f9def7c03ab81859d0`.

Content-addressed rows and edition membership preserve earlier versions and prevent duplicate logical imports. The **Import New Historical Data** button scanned the actual inbox during the WebView2 test, recognized the committed edition and reported 250,817 matches. No real ZIP was present; the valid and negative ZIP test cases used isolated fixtures. SQL crash recovery and failover were not fault-injected.

## Retrospective experiment HIST-001

Parameters and coverage were committed before model evaluation in `a8e16a9311f2f144ac1d669880324c098c9e4379`. English E0 season 2023/24 initialized the models, then each model scored the same 380 fixtures in 2024/25. Observations update after all forecasts for a calendar day. Market quotes were excluded from model inputs. Historical publication and revision clocks remain unknown.

| Model | Multiclass Brier | Mean log loss |
|---|---:|---:|
| Uniform | 0.666667 | 1.098612 |
| Bayesian league frequency | 0.656344 | 1.082314 |
| Elo | 0.607254 | 1.012776 |
| Davidson | 0.606146 | 1.012024 |
| Poisson | 0.592131 | 0.990605 |
| Dixon–Coles | 0.591432 | 0.989147 |
| Seeded Monte Carlo | 0.592293 | 0.991001 |

The models used one prespecified season. These descriptive differences do not establish prospective improvement. No model was promoted. SymPy verified zero net probability mass from the four-cell Dixon–Coles correction. On the first evaluation input SciPy, R and Octave independently checked labeled probabilities. Maximum absolute differences were 2.22e-16, 2.22e-16 and 3.89e-16 respectively, against tolerance 1e-10.

The E0 evaluation season contained 155 home wins, 93 draws and 132 away wins. Complete preclosing Bet365 1X2 odds were available for all 380 selected source rows. The calibration panel compares their normalized market probability with observed frequency by bin. Quote timestamps and historical freshness remain unknown.

## Windows acceptance

The WebView2 smoke opened England, E0, 2024/25 and displayed the 6 × 6 count matrix, 30 rows on the first match page, 18 market source/stage entries for the selected match, a 38-match team history, all 565 source selections, seven model comparisons and four independent witnesses. It opened original field values, advanced a match page and tested the import button. The screenshot records the actual 1684 × 1031 viewport.

The final Release build had zero warnings and errors. All **54 Observatory checks and 353 prior acceptance checks passed**, including 281 existing instrument checks and 72 Commander tests. The authenticated scientific instrument center, its 43-card GUI smoke, the prospective chain and the Godot smoke were covered by the existing acceptance entry point. The original 180 model forecasts and their 18 fixtures replayed at ledger head `15028640d0a99ccf85d06c11c2710c7ccbab54407a2e83db8e62ac856c983ca5`. Its SQLite SHA-256 remained `5d1203aa2ed3963e71e0260235bd851e27aca3784e6338523754f23e2bbc47e3`. The original 45 J: and 17 G: donor copies also passed their preservation checks.

The prospective interface additionally exposes full-time score-grid mass and expected goals, the frozen Dutch/Portuguese risk–coverage comparison, a Commander launch control and optional local Qwen classification of two outcome-gate flags. One malformed or disagreeing AI result was withheld. The subsequent bounded interpretation matched the independently recorded gate. Neither request included historical datasets. There is no separately validated in-play or exact-score retention model.

## Reproduce

Tested application commit `2a6d9e914f52cf637185a2ce32724354146a4911`. Verified historical edition `d11f8cecf765f556ec6ed8e226b572a13327335d4aeea2aa7fdc15bff9feebdb`. The frozen protocol, source and migrations are under `optional/odds-observatory/historical`. The local custody objects, edition and database receipt are under `optional/odds-observatory/state/historical`. The engineering receipt and acceptance log are under `optional/odds-observatory/observed`. Database locations were checked on C:. Imports use the operator's already-configured identities. No permissions, services or database configurations were changed.

Run from `C:\xampp\DRAGONHYDRA-REGENESIS`. Close the open Observatory window before the GUI smoke or HTTP test suite so the test can own port 80.

~~~powershell
pwsh -NoProfile -File .\OddsObservatory.ps1 history
pwsh -NoProfile -File .\OddsObservatory.ps1 history-import
& 'C:\Users\Administrator\anaconda3\python.exe' -I -B -X utf8 optional/odds-observatory/historical/entry.py --deep
pwsh -NoProfile -File .\OddsObservatory.ps1 test
pwsh -NoProfile -File .\OddsObservatory.ps1 smoke
pwsh -NoProfile -File .\OddsObservatory.ps1 replay
pwsh -NoProfile -File .\Commander.ps1 prior-tests
pwsh -NoProfile -File .\Commander.ps1 test
pwsh -NoProfile -File .\Commander.ps1 verify
~~~
