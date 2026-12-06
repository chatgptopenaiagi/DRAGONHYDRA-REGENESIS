# DragonHydra Odds Observatory verification

The Windows WebView2 application opened through the operator launcher on DESKTOP-5KFJFVE. Both dedicated SQL stores returned the same SHA-256 for the published fixture data and the same independent verification receipt for Hamburger SV versus FC Schalke 04.

| Observed on 2026-12-06 UTC | PostgreSQL 18 | SQL Server 2022 |
|---|---:|---:|
| Fixtures | 18 | 18 |
| As-issued model forecasts | 180 | 180 |
| Score-grid cells from post-issue replay | 41,353 | 41,353 |
| Cognitive instrument results | 558 | 558 |
| Historical holdout matches | 153 | 153 |
| Verification receipts, including one fixture MCP audit | 109 | 109 |
| Contradictions recorded / market-odds snapshots | 0 / 0 | 0 / 0 |

Each database has two immutable view publications over the same 180 forecasts. The active edition includes byte-exact CSV and a decimal string for each full-precision Monte Carlo seed. It uses 549 ordered chunks. The application reads SQL Server via Windows integrated authentication. Its fixed PHP queries execute in the contained reader's context. A PostgreSQL operator credential is accessed only inside the native database bridge. MariaDB was stopped before and after the real launcher check.

## Scientific reading

Of nine BL1 fixtures, two passed the outcome gate. Of nine BL2 fixtures, three passed. All 18 had issuance coverage. The gate retained five fixtures for home/draw/away evaluation and abstained on thirteen. The ledger contained zero reconciled results. Brier and log-loss therefore have no prospective values. BL1 has a separate historical 153-match comparator. Its earlier model configuration and retrospective timing are visible in the interface.

For Hamburger SV versus FC Schalke 04, static Poisson assigned its modal regular-time final score, 1–1, a probability of 10.23%. The displayed heat map shows that distribution. The registered outcome gate retained this fixture. The study has no rule that promotes a specific scoreline or predicts the next goal.

SciPy, R and Octave each checked static Poisson, dynamic Poisson and dynamic Dixon–Coles. All nine comparisons passed. Among the 27 signed home/draw/away differences, the largest absolute difference was 3.331e-16 with tolerance 1e-10. Subsequent acceptance runs read the existing receipt in both stores. These results measure numerical agreement for this fixture.

## Reproduce

From C:\xampp\DRAGONHYDRA-REGENESIS run the following. Close the interactive window before the test and smoke commands because each opens its own loopback site.

~~~powershell
.\OddsObservatory.cmd
pwsh -NoProfile -File .\OddsObservatory.ps1 build
pwsh -NoProfile -File .\OddsObservatory.ps1 replay
pwsh -NoProfile -File .\OddsObservatory.ps1 test
pwsh -NoProfile -File .\OddsObservatory.ps1 smoke
pwsh -NoProfile -File .\Prospective.ps1 test
pwsh -NoProfile -File .\Commander.ps1 verify
~~~

| Acceptance check | Result |
|---|---|
| Release build with .NET SDK 10.0.401 | Exit 0, zero warnings and errors |
| Observatory tests | 37 passed, including 14 live XAMPP/PHP/SQL HTTP tests |
| Existing Prospective suite | 34 passed |
| Frozen evidence verification | Exit 0, 85 Commander files and 252 prior Git blobs checked |
| Prospective chain | Exit 0, 20 events, two captures, 18 forecasts × 10 models |
| WebView2 smoke | Exit 0, 18 selectable fixtures, 11 model/policy rows, 14 instrument cards, 36 visible cells, reliability diagram, sparkline and both retention states |
| Normal Windows launcher | Exit 0, visible titled window, owned HTTP listener on 127.0.0.1:80, uncredentialed request HTTP 403, port released on close |
| CSV | Both SQL publication digests matched. Native and HTTP exports matched the sealed CSV. Modified input was rejected. Equal repeated exports produced equal hashes. |

No tests were skipped in either suite. The tests cover swapped outcome labels, invalid values, missing truth, unavailable data, invalid temporal evidence, clock boundaries and a stale publication. The Monte Carlo replay reproduced its original seed and 10,000 draws. Git diff whitespace validation passed.

## Evidence identifiers

| Item | SHA-256 or Git commit |
|---|---|
| Tested implementation | `d87de4b0c76028eb65b642e8c1b43bf17955a37f` |
| Current SQL view | `13b4fc6d1854bfc970cc7607a586f338a24437d6fd217ec6f5481b7cb27d9fe6` |
| Prospective ledger head | `15028640d0a99ccf85d06c11c2710c7ccbab54407a2e83db8e62ac856c983ca5` |
| Original Prospective SQLite bytes before and after | `5d1203aa2ed3963e71e0260235bd851e27aca3784e6338523754f23e2bbc47e3` |
| Fixture forecast | `570794302a7a81109de42e9c8f92560aee660d2f8c988c0c7f3f5b1e08106ced` |
| Appended verification | `mcp-87202294a19ff1b59e41bfb43d8ec8d339734c5d1a9da6ad7dcee91b28a88521` |
| Reproducible CSV/JSON bundle | `ed7d1800af58d68f9b92237fbf53c01b664b93164827c10f0b2e1e9895fbf29f` |

The project evidence is under `optional/odds-observatory/observed/`. ENGINEERING-RECEIPT.json contains both database inventories, signed differences, checksums and software versions. ACCEPTANCE-LOG.json contains exact commands, exit codes and outputs. The launchable project entry points are `OddsObservatory.cmd` and `OddsObservatory.ps1`. The project README documents interface controls, provenance, export fields and future authorized publication. Runtime exports are written to `optional/odds-observatory/state/exports/<bundle digest>/`.

## Limits and resolved failures

The GUI uses post-issue score-grid supplements linked to original as-issued probabilities. The native Prospective format is JSON. A new CSV v1 tabulates the sealed fields. No historical market-odds file was present. Future outcome reconciliation and a fresh cohort launch were outside this verification. Missing cancellation diagnostics, SQL/CUDA/SymPy fixture-level numerical checks and exact-score policy evidence remain visible as unsealed. New evidence acquisition is available separately in Prospective.

SQL Server shared-memory authentication and PostgreSQL loopback authentication use the operator's existing accounts. Least-privilege routine writer provisioning and live failover remain open. The two writes commit in sequence. The publish pointer advances after both succeed. Crash injection was not exercised. WebView2 used the installed runtime 158.0.4370.61; screenshot viewport was 1684 × 1031 on the available desktop.

Interim failures included SQL Server error 15590 during impersonation, an open PDO cursor that blocked fixture-audit retrieval, and an Apache directory rule that blocked the entry URL. The final application uses checked reader procedures, explicit cursor closure and a single file alias. The original command launcher also encountered the legacy Windows PowerShell execution policy. The tested launcher opens the installed PowerShell 7 using its existing policy. The live tests and normal operator launch passed after these fixes.
