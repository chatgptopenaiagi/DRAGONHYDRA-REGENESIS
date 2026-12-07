# DRAGONHYDRA REGENESIS

**DragonHydra Odds Observatory · Local-first scientific intelligence and verification platform**

DragonHydra connects human-directed research, local AI interpretation, independent mathematical instruments and traceable evidence. Its first scientific problem is deceptively simple: a probability vector can sum correctly while assigning the wrong value to an outcome. Its original Disagreement Observatory retains the reference and candidate values, source and observation clocks, disposition and SHA-256 receipt. The optional Odds Observatory extends this method to sealed prospective football forecasts, historical analysis and independent instrument checks.

The project is a research environment, not evidence of superior forecasting performance or a betting recommendation. Artificial intelligence supplies proposals; independently computed evidence determines whether a claim is supported.

## Eight intelligence layers

| Layer | Current implementation and evidence | Status at the checkpoint |
| --- | --- | --- |
| Cognitive | [Local Qwen and native workspace](optional/odds-observatory/NATIVE-WORKSPACE.md); [12-provider center](optional/provider-center/README.md) | 30B endpoint exercised; cloud paths simulated; four-precision model comparison planned |
| Scientific | [Mathematical reference](MATHEMATICAL-INSTRUMENTS.md); [cross-engine laboratory](research/fusion/MATHEMATICAL-INSTRUMENTS.md) | Independent numeric and symbolic checks recorded |
| Computational | [Fusion instruments](research/fusion/README.md); [native workspace](optional/odds-observatory/NATIVE-WORKSPACE.md) | Python/Anaconda, C++, .NET and fixed CUDA witness exercised; Rust batch adapter unavailable |
| Visual | [Scientific visualization](research/fusion/README.md); [Godot viewer](viewer/godot/README.md) | Native views and scientific figures recorded; ComfyUI integration planned separately |
| Persistent | [Sealed ledger](research/pfo/README.md); [SQL research](research/fusion/SQL-RESEARCH.md); [native findings](optional/odds-observatory/NATIVE-WORKSPACE.md) | SQLite plus mirrored PostgreSQL and SQL Server evidence |
| Predictive | [Prospective forecasting](research/pfo/README.md); [historical football intelligence](optional/odds-observatory/historical/README.md) | 18 fixtures, 180 sealed model forecasts; 250,817-match private historical edition observed |
| External | [External data sources](optional/odds-observatory/README.md); [Sportmonks audit](optional/odds-observatory/SPORTMONKS-MCP-AUDIT.md) | TheSportsDB and Sportmonks operator-triggered adapters; Sportmonks live entitlements unverified |
| Engineering | [Commander](research/commander/README.md); [operating scope](AGENTS.md); [capability registry](CAPABILITY-REGISTRY.json) | Codex task lineage and bounded MCP instruments documented; MiauMiau is the human-directed coordination concept |

## Verified checkpoint (7 December 2026)

The [Liverpool verification report](optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-VERIFICATION.md) records 106 regression tests, seven native-window checks and all 32 category combinations passing. Offline replay verified 180 model records across 18 fixtures, 20 ledger events and zero reconciliations. Both database engines retained their earlier forecast fingerprints. That acceptance increment made zero live Sportmonks calls and zero production database writes.

The earlier [native scientific workspace acceptance](optional/odds-observatory/observed/DHR-NATIVE-001-verification.md) recorded an authorized SciPy finding in both dedicated databases, with identical receipt SHA-256. The served Qwen 30B proposed Brier 0.3875; SciPy and CUDA independently measured 0.2 on the fixed synthetic calibration fixture. The incorrect AI proposal was recorded as rejected, not promoted into the ledger.

These are time-scoped engineering observations, not current runtime claims. The source checkpoint preceding this documentation revision is `93a5cf22e184dba459375c5dfb15b529612dd098`. The Liverpool tested implementation is `779f9910d59b52e47bf44009e415f09767f1676d`.

## Start on the configured Windows workstation

~~~powershell
Set-Location -LiteralPath 'C:\xampp\DRAGONHYDRA-REGENESIS'
.\OddsObservatory.ps1 findings
.\OddsObservatory.ps1 liverpool
.\OddsObservatory.ps1 replay
~~~

These launch or inspect the existing local application. Replay does not issue forecasts or request external data. For prerequisites, regression commands, database read-back and artifact integrity, see [Reproducibility](docs/REPRODUCIBILITY.md). A fresh clone alone does not recreate private history, Windows credentials, local models or the SQL installation.

## Original Disagreement Observatory

The deterministic CPU reference remains available independently:

~~~powershell
.\Observatory.ps1
.\Observatory.ps1 compare -InputFile .\fixtures\swap-example.json
.\Observatory.ps1 test
.\Observatory.ps1 verify
.\Observatory.ps1 replay
~~~

The default view shows the source date, capture date, association failures and synthetic holdout scores. Compare accepts a JSON array of domain labels and two arrays of label/percentage pairs named reference_pct and candidate_pct. A missing comparison side produces ABSTAINED; a missing label inside a supplied claim produces CONTRADICTED. A completed scientific comparison returns zero for any disposition; a failed integrity check returns nonzero. Verify checks frozen inputs, expected dispositions and observed output. Replay emits the canonical JSON payload as one line; the committed observation uses UTF-8 with a single LF terminator. The tools use isolated Python and the standard library.

## Documentation and evidence

- [Architecture and governance](docs/ARCHITECTURE.md)
- [Living instrument registry](docs/INSTRUMENTS.md)
- [Reproducibility and read-only verification](docs/REPRODUCIBILITY.md)
- [Evidence index, screenshots and SciPy receipt](docs/evidence/README.md)
- [Scientific method](SCIENTIFIC-METHOD.md) and [original architecture](ARCHITECTURE.md)
- [Recovery manifest](RECOVERY-MANIFEST.json), [donor registry](DONOR-REGISTRY.json), [original verification](VERIFICATION-REPORT.md) and [engineering receipt](ENGINEERING-RECEIPT.json)

The original recovery evidence remains in evidence/historical.json, evidence/screenshot.json, evidence/cohort-audit.json and evidence/survivor-summary.json. The frozen comparison expectations and results remain in fixtures/expectations.json and results/observed.json.

## Governance

Local computation and sealed replay must not require external accounts. Cloud interpretation begins disabled. External requests are explicit and bounded, with per-request authorization, quota tracking and no background polling or automatic retry in the sports adapters. Personal credentials are held in Windows Credential Manager; never commit them. Database writes require separate authorization. Evidence captures and subsequent evaluations cannot overwrite issued forecasts. Private datasets, model weights, credentials and temporary outputs remain outside publication scope.

**REVEALING INFINITY. EXCELSIOR!**
