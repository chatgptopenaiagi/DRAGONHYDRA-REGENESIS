# DHR-NATIVE-001 · Scientific workspace verification

The Windows Observatory opened from the delivered launcher on DESKTOP-5KFJFVE. The primary navigation exposes Settings, the prospective forecasts and Cognitive & findings. The live window had process ID 8808 at 2026-12-07T06:36:02.9665620Z. A second launch focused the same process.

Tested implementation `4f5dd01931859223e954ae4cead6ad3f24c0dd76`. Project root `C:\xampp\DRAGONHYDRA-REGENESIS`. Desktop chat `01a24bf8-b9a9-7893-aa7e-3906d1211488`.

## Authorized SQL operation

| Dedicated database | Rows before | Rows after | Read-back |
|---|---:|---:|---|
| PostgreSQL 18 · dragonhydra_odds | 0 | 1 | Canonical content and SHA-256 matched |
| SQL Server 2022 · DragonHydraOdds | 0 | 1 | Canonical content and SHA-256 matched |

Shared receipt **`46bf7556e109b91b7268177775b4917d7bcd54c94b2abb37b17cc32564bd61f7`**. The calibrated eight-row synthetic fixture had SHA-256 `4d59a1804c06656f74060736385177beacc77e307f136ae0c8e4b77a3c5fd3df`. SciPy returned binary Brier **0.2** and OLS slope **0.833333333333333**. The table stores the full receipt. Its raw-second-moment variance probe also records the numerical cancellation contradiction separately.

PostgreSQL uses a statement-level append-only trigger. SQL Server uses native append-only ledger storage. The newly approved application insert ran once per store. The read-only post-check compared every field of the receipt and recomputed its hash. The existing fixtures, model runs and sealed forecasts matched their respective pre-write byte fingerprints in both engines. The local prospective ledger replay verified 18 fixtures and 180 model records at head `15028640d0a99ccf85d06c11c2710c7ccbab54407a2e83db8e62ac856c983ca5`. The historical UI returned 250,817 matches from its existing edition.

## Main-window acceptance

| Component | Observed behavior |
|---|---|
| Local Qwen | The application attached to 127.0.0.1:18080 and sent the registered question to the served 30B model. Qwen proposed Brier 0.3875 and slope 0.83333333333. SciPy measured 0.2 and 5/6. The verifier classified the proposal as **rejected hypothesis**. The 4B selector reported its model unserved. |
| Provider settings | Settings opened a native owned modal with all twelve historical provider records. Synthetic keys were saved, replaced, removed and read back in an isolated Windows Credential Manager namespace, which was empty after cleanup. API-Sports is the single quota-exempt account check. OpenAI and Anthropic discovery and interpretation were exercised with fake transports. |
| Kernel | The native ledger page replayed the fixed cutoff, ten model records per fixture, labeled probabilities and entropy against the sealed records. The eight-row calibration exercise separately measured Brier, log loss and reliability. The original configuration and supplemental receipt are visible for each fixture. |
| Scientific instruments | Fixed stdio MCP requests returned verified results for SciPy, SymPy, R, Octave, Maxima, gretl, C++ and SQLite. Rust reported no available batch adapter. |
| CUDA | The fixed FP64 witness returned Brier 0.2 and OLS slope 5/6 using eight threads. A separate GPU snapshot showed 36.31 °C, 3860 / 6144 MiB and 8.24 W. CPU fallback passed an injected unavailability test. This experiment measured agreement only. |
| Native database adapters | The live controls read both dedicated stores through the existing PostgreSQL Credential Manager and SQL Server integrated-authentication paths. Each contained 18 fixtures, 180 model runs and 180 sealed forecasts. |
| Sealed forecasts | The Chromium selector and local ledger both loaded the prospective cohort. The original view exercised fixture filtering, an abstention result, score grid, calibration, MCP receipt and SQL publication. |
| Human authority | The Cancel-default dialog identifies the destination, exact method and operation, model when applicable, and possible charges. Cancelling discovery or interpretation made zero provider requests. Dismissal denied permission. Credential changes and database appends use per-action confirmation. The native append control dispatched the exact approved hash to an isolated writer in the positive UI test. A cancelled append left actual SQL counts unchanged. |
| Persistent knowledge | Findings read identical content from both SQL engines and the local archive. Local receipts retain rejected proposals and witness discrepancies. Unapproved additional receipts stayed local. Findings can be selected by source, paged, and looked up by their SHA-256. |

The provider identities and account/documentation URLs come from the original application catalog and the pinned Football Live, Genesis mobile and SCRAPP sources in `optional/provider-center/PROVENANCE.json`. The catalog excludes the disputed legacy `theoddsapi_com` identity. The exact membership and order of an older twelve-card screen remain unverified. Only a fixed pair of Boolean flags can leave the machine for gate interpretation. Free-form local Qwen replies stay in the local UI. A new process starts with cloud interpretation disabled. Published model lists and selected routes last for the current session.

## Checks and commands

| Check | Result |
|---|---|
| Release build | Exit 0, zero warnings and errors |
| Observatory regression suite | 66 passed |
| Native provider acceptance | 51 passed |
| Native scientific workspace acceptance | 22 passed, including explicit Rust availability status |
| Historical and prospective Chromium smoke | Exit 0 |
| Protected ledger replay and Commander integrity | Exit 0 |
| Existing scientific and provider regression suites | 313 passed across seven suites |
| Standalone Credential Manager namespace regression | 4 passed |

Run in PowerShell from the project root. Close the app normally before the build and run each window test sequentially.

```powershell
.\OddsObservatory.ps1 build
.\OddsObservatory.ps1 test
.\OddsObservatory.ps1 api-smoke
.\OddsObservatory.ps1 science-smoke
.\OddsObservatory.ps1 smoke
.\OddsObservatory.ps1 replay
.\Commander.ps1 verify
foreach ($suite in 'Observatory','Research','DynamicLab','Prospective','InstrumentCenter','Commander','ProviderCenter') { & ".\$suite.ps1" test }
.\ProviderCenter.ps1 vault-test
.\OddsObservatory.ps1 findings
```

Project instructions are in `optional/odds-observatory/NATIVE-WORKSPACE.md`. Full command logs are in `optional/odds-observatory/state/final-*.log`. The local engineering receipt under `optional/odds-observatory/observed` contains per-engine fingerprints, measured checks, receipt fields and the native launch observation.

## Recovered failures and limits

A preliminary web test encountered the other GUI test's port 80 listener. The final run executed these tests serially. During database validation, SQL Server's driver returned values unsuitable for JSON UTF-8 hashing. The final fingerprint uses ordered length-delimited driver bytes for each engine. The first JSON read-back also exposed conversion of an empty failure map to an array. The corrected reader verified the original stored bytes and object structure without a second insert.

Only the existing 30B listener was active. Rust execution, authenticated external connectivity with a production key, charges, and cloud-model output remain unverified. The provider tests used synthetic credentials and exercised approval, rejection, redirects, TLS failures, unavailable providers and local fallback. No model was promoted. The SQL acceptance inspected append-only protection through local metadata and avoided destructive mutation probes.
