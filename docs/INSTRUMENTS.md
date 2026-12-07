# Living instrument registry

Status records are scoped to the 7 December 2026 Observatory checkpoint and its earlier instrument experiments. **Observed** means a recorded exercise, not a guarantee of current availability. **Simulated** means synthetic inputs or fake transport. **Unavailable** and **Planned** are not successes. Update this document with a dated receipt and exact version or configuration when an instrument is reverified.

Machine-readable sources: [root capability registry](../CAPABILITY-REGISTRY.json), [fusion capability registry](../research/fusion/CAPABILITY-REGISTRY.json), [SQL Server capability registry](../capabilities/sqlserver-2022/CAPABILITY-REGISTRY.json), [native scientific receipt](../optional/odds-observatory/observed/DHR-NATIVE-001-receipt.json).

## Mathematical and computational instruments

| Instrument | Role and status |
| --- | --- |
| Python standard library | Observed deterministic reference and exact-rational checks; independent of cloud services |
| Anaconda, NumPy, SciPy | Observed local scientific runtime; calibration, Brier, OLS, entropy, fitting and numerical contradiction checks |
| SymPy and Maxima | Observed symbolic verification; exact fractions and residuals |
| R and Octave | Observed independent numerical calibration witnesses and statistical checks |
| gretl | Observed time-series synthetic diagnostics; not a claim of out-of-sample superiority |
| C++ | Observed native batch and local SQL client checks |
| .NET and WebView2 | Observed native Windows application and UI checks |
| CUDA | Observed eight-thread FP64 synthetic calibration witness with Brier 0.2; CPU fallback tested |
| Rust | Unavailable batch adapter at native acceptance; future work |
| SQLite | Observed local ledger, reference queries and replay |
| PostgreSQL 18 and SQL Server 2022 | Observed dedicated scientific stores, matching receipt content and independent fingerprints |

[Mathematical conventions](../MATHEMATICAL-INSTRUMENTS.md) · [Cross-engine experiment measurements](../research/fusion/MATHEMATICAL-INSTRUMENTS.md) · [Native workspace verification](../optional/odds-observatory/observed/DHR-NATIVE-001-verification.md)

## Local and external cognitive instruments

| Instrument | Status |
| --- | --- |
| Qwen 30B at 127.0.0.1:18080 | Observed. The served model proposed an incorrect Brier score; the independent verifier rejected it. |
| Qwen 4B | Unavailable on the authorized listener in the recorded run. |
| Qwen3-Coder-30B-A3B Q4_K_M | Reported operational baseline for the workstation; model variant is not established by the native receipt alone. |
| Q8_0, UD-Q8_K_XL, BF16 | Planned controlled comparisons against the baseline. No performance or installation claim. |
| 12-provider API Integration Center | Observed native UI; synthetic credential operations, fake transports and authorization tests. |
| OpenAI / Anthropic | Simulated model discovery and gate interpretation; live paid requests not verified. |
| API-Sports | Recorded explicit quota-exempt account-check path; do not generalize this exemption. |

The historical provider catalog and identity decisions are in [provider provenance](../optional/provider-center/PROVENANCE.json), [provider guide](../optional/provider-center/README.md) and [native workspace](../optional/odds-observatory/NATIVE-WORKSPACE.md). No credentials or model files belong in this registry.

## Forecasting and external evidence

| Instrument | Role and status |
| --- | --- |
| Local prospective models | Observed issuance and replay: uniform, smoothed historical frequency, Elo, Davidson, static/dynamic Poisson, dynamic Dixon–Coles, team-conditioned Bayesian model, Monte Carlo and ensemble |
| OpenLigaDB | Observed source of first prospective captures; separate explicit acquisition operations |
| Football-Data.co.uk | Observed private historical edition of 250,817 matches; publisher terms and source provenance apply |
| TheSportsDB | Observed public Arsenal receipt in both SQL stores; optional V2; second capture origin unresolved |
| Sportmonks Football V3 | Simulated Liverpool and quota-aware adapter tests; token rotation and live account entitlements unverified |
| Sportmonks upstream MCP 1.5.0 | Audited, not activated; local bounded adapter replaces the unsafe startup/authentication behavior |

[Prospective research](../research/pfo/README.md) · [Historical research](../optional/odds-observatory/historical/README.md) · [Sportmonks source audit](../optional/odds-observatory/SPORTMONKS-MCP-AUDIT.md) · [Latest capture evidence](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-RECEIPT.json)

## Visual and engineering instruments

| Instrument | Role and status |
| --- | --- |
| Native Windows Observatory and Instrument Center | Observed user interface and local scientific controls |
| Godot | Observed synthetic numerical viewer; broader visualization is optional |
| Blender | Observed rendered synthetic Brier surface |
| LabPlot | Observed window; CLI export failed and CSV ingestion was not verified |
| ComfyUI | Planned separate AI-LAB visual intelligence instrument. No integration, model download, CUDA benchmark or runtime success is claimed here. |
| Codex | Recorded engineering lineage, task 01a24bf8-b9a9-7893-aa7e-3906d1211488 |
| MCP | Observed fixed local scientific stdio instruments and simulated bounded sports adapter |
| MiauMiau | Human-directed coordination concept; no independent direct Windows/Codex execution bridge established by this checkpoint |

[Instrument Center](../research/fusion/README.md) · [Commander](../research/commander/README.md) · [Research backlog](../RESEARCH-BACKLOG.md)

For each future registry entry record: instrument ID, version, implementation path, source and license, operation limits, input hash, observed output and tolerance, elapsed time/resources, receipt hash, status and known limitations.
