# Instrument registry

Status describes the recorded checkpoint on 7 December 2026. **Verified** identifies a specific observed operation. **Conditional** means that use depends on a local runtime, credential, service or subscription. **Planned** identifies future work. When an entry changes, record the operation, input, engine version and receipt that support its new status.

| Instrument | Status and verified scope | Evidence |
|---|---|---|
| Forecasting kernel | **Verified.** Elo strength, static and dynamic Poisson, Dixon–Coles low-score correction, Davidson draws, league frequency, uniform baseline, Bayesian team model, Monte Carlo and ensemble forecasts. Each issued fixture has ten model records. | [Prospective protocol](../research/pfo/protocol.json) |
| Uncertainty and model comparison | **Verified.** Multiclass Brier and log loss, entropy, reliability, disagreement, coverage and retained-set comparisons. Retrospective results have their own time partitions and promotion criteria. | [Probability lab results](../research/dpal/REPORT.md) |
| Python, NumPy and SciPy | **Verified.** CPU reference and independent numerical witnesses for score grids and synthetic statistics. The eight-row SciPy calibration receipt records Brier 0.2 and OLS slope 5/6. | [Canonical SciPy receipt](evidence/scipy-calibration-eight.json) |
| SymPy and Maxima | **Verified.** Independent exact algebra for calibration and risk derivatives. | [Mathematical experiments](../research/fusion/MATHEMATICAL-INSTRUMENTS.md) |
| R, GNU Octave and gretl | **Verified.** R and Octave provided independent numeric witnesses. gretl checked synthetic regression and time-series calculations. | [Cross-engine results](../research/fusion/observed/science.json) |
| C++, CUDA and Rust | **Verified for C++ and the fixed CUDA calibration witness.** CUDA matched the CPU reference on the eight-row test. GPU availability is conditional. The native workspace reported its Rust batch adapter unavailable. | [Native workspace verification](../optional/odds-observatory/observed/DHR-NATIVE-001-verification.md) |
| SQLite, PostgreSQL and SQL Server | **Verified.** Local receipt replay, typed scientific exchange, sealed SQL publication and hash-identical findings. The two SQL readers require configured local access. | [Storage architecture](ARCHITECTURE.md) · [Database comparison](../research/fusion/observed/database.json) |
| Local Qwen and bounded MCP | **Conditional.** The native workspace exercised Qwen3-Coder-30B on the existing loopback listener. Commander separately evaluated a 4B model. A model reply is a proposal that a registered instrument can check. | [Native acceptance](../optional/odds-observatory/observed/DHR-NATIVE-001-verification.md) · [Commander receipts](../research/commander/README.md) |
| API Integration Center | **Conditional.** Settings exposes twelve provider cards. OpenAI and Anthropic discovery and interpretation passed simulated checks. Each chargeable request requires a new confirmation. | [Provider provenance](../optional/provider-center/PROVENANCE.json) · [Native acceptance](../optional/odds-observatory/observed/DHR-NATIVE-001-verification.md) |
| OpenLigaDB and historical files | **Verified.** OpenLigaDB supplied the sealed prospective cohort. A separate local Football-Data.co.uk import produced 250,817 historical matches. The repository carries provenance and verification records. | [Prospective sources](../research/pfo/SOURCES.json) · [Historical verification](../optional/odds-observatory/observed/HIST-001-verification.md) |
| TheSportsDB | **Verified for one V1 Arsenal lookup and mirrored receipt.** V2 and rate-limit behavior were exercised with simulated responses. | [Source acceptance](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-VERIFICATION.md) |
| Sportmonks Football V3 | **Verified offline.** The native Liverpool view exercised a simulated fixture page, category choices and whole-page access denial. Live Liverpool coverage and add-ons remain conditional on account entitlement. | [MCP audit](../optional/odds-observatory/SPORTMONKS-MCP-AUDIT.md) |
| Windows Observatory and Scientific Instrument Center | **Verified.** The WebView2 fixture view shows probabilities and receipt context. WPF exposes Settings and Findings. The Instrument Center shows cross-engine comparisons and experimental figures. | [Evidence gallery](evidence/README.md) · [Instrument Center](../research/fusion/README.md) |
| Godot | **Verified in a bounded viewer.** The headless check covered 153 frozen Bundesliga fixtures and 1,377 displayed probability cells. | [Viewer and probe](../viewer/godot/README.md) |
| Blender and LabPlot | **Verified for Blender.** Blender rendered the expected Brier surface. LabPlot accepted CSV interchange, but its CLI export returned exit 1 and produced no verified PNG. | [Brier surface](../research/fusion/observed/brier-surface.png) · [Instrument registry](../research/fusion/CAPABILITY-REGISTRY.json) |
| ComfyUI | **Planned.** A candidate for visualizing already-verified artifacts. No Observatory adapter, accepted workflow or verification receipt is recorded for this checkpoint. | |

The laboratory also maintains a machine-readable [Instrument Center capability registry](../research/fusion/CAPABILITY-REGISTRY.json). Installation, successful invocation and agreement with an independent reference are distinct observations.

## Market comparison instruments

The baseline is `517e432`. The new `market-comparison/1` module calls the original `odds_market` and `score_model` CPU functions. Regression data is the pinned synthetic market day. The new instruments produce exploratory outputs. Original schema-1 receipts, prospective model configurations and issuance hashes retain their original definitions. [Market-day fixture](../research/markets/fixtures/market-day.csv) · [Calculation source](../research/markets/calculations.py)

| Instrument | Inputs and convention |
|---|---|
| Implied probability | For an open decimal price d, implied mass is 1/d. |
| Overround, proportional no-vig and fair price | For one complete open bookmaker snapshot, S = Σ(1/d). Overround is S − 1. The no-vig probability is (1/d)/S and its fair price is the reciprocal. |
| Observed closing-line proxy | Same bookmaker, market and selection in distinct eligible snapshots. Earlier price divided by later price minus one. Both observation clocks and IDs accompany the result. |
| Score-model scenarios | Supplied home and away scoring rates produce independent Poisson probabilities. A supplied ρ adds a Dixon–Coles comparison. Negative corrected cells and grid mass errors over 10⁻⁸ fail validation. |
| Model edge and unit return | A probability difference is p(model) − p(no-vig). Net expected return at a decimal price is p(model) × d − 1. These depend on model assumptions. |
| Sealed model comparison | Reads any of the ten originally issued H/D/A vectors under its evidence clock, exact identity and receipt. The source vector retains its sealed status. The comparison receives an exploratory label. |

The original CPU catalogue also covers conditional and Bayesian probability, linear fitting, Wilson intervals, Elo, calibration, seeded Monte Carlo, entropy, sensitivity and proper scores. The broader catalogues document frozen model selection, risk–coverage, Gaussian experiments, exact algebra, optimization, descriptive statistics and independent engine probes with their respective baselines. [CPU reference instruments](../MATHEMATICAL-INSTRUMENTS.md) · [Dynamic Probability Lab](../research/dpal/REPORT.md) · [Fusion experiments](../research/fusion/MATHEMATICAL-INSTRUMENTS.md) · [Commander](../research/commander/README.md)
