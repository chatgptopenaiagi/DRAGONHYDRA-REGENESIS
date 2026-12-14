# DragonHydra Odds Observatory (REGENESIS)

DragonHydra is a local-first scientific forecasting platform. Select a football fixture to see what each model predicted before kickoff, which evidence it could use, and why the ensemble retained or abstained. The Windows Observatory shows the outcome labels, forecast cutoff and receipt alongside each result.

**Verified checkpoint · 7 December 2026.** On the configured workstation, 106 regression tests and seven native-window checks passed. All 32 combinations of Sportmonks data categories were checked. Replay recovered 180 sealed model records across 18 fixtures, with zero reconciled outcomes at the checkpoint. Forecast accuracy awaits those outcomes. [Verification report](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-VERIFICATION.md)

## Explore bookmaker odds offline

The market beta adds recorded price movement, strict time cutoffs, tied best prices and comparisons of bookmaker margins. Distributions include a Windows x64 executable, a Python wheel and an offline Android report viewer. [Beta usage and build instructions](../docs/MARKET-BETA.md)

Run these commands from the repository root. The sample contains 27 synthetic observations across two fixtures and three bookmakers, including a suspension and a price first observed after kickoff. The HTML viewer displays bookmaker and model probabilities side by side. Expand a calculation to inspect its inputs and source hashes.

```powershell
$edition = .\MarketObservatory.ps1 demo --library .tmp/market-editions | ConvertFrom-Json
.\MarketObservatory.ps1 explore $edition.path --output .tmp/market-overview.html
.\MarketObservatory.ps1 compare $edition.path --match harbour-vale --rates 1.4 1.1 --rho -0.05
.\MarketObservatory.ps1 verify
```

Import a personal CSV, JSON or SQLite export to repeat the workflow on your own data. The beta suite passed 200 tests and replayed all 180 sealed forecasts. [Import and calculation guide](../docs/MARKET-RESEARCH.md) · [Verification run](../docs/verification/MARKET-002.md) · [Release receipt and checksums](../docs/verification/MARKET-002-RELEASE.md)

## Eight intelligence layers

| Layer | What it does in the current implementation |
|---|---|
| Probability Observatory | Compares named Home, Draw and Away probabilities across models for the same fixture. [Observatory guide](../optional/odds-observatory/README.md) |
| Contradiction Engine | Detects a swapped Draw/Away pair even when the probability total passes. [Comparison kernel](../kernel.py) |
| Temporal Intelligence | Records capture and issuance clocks and enforces the evidence cutoff when replaying a forecast. [Prospective ledger](../research/pfo/README.md) |
| Uncertainty Laboratory | Measures disagreement, entropy, calibration and loss, including coverage when the policy abstains. [Dynamic Probability Lab](../research/dpal/REPORT.md) |
| Evolution Engine | Compares model generations on frozen chronological holdouts under preregistered criteria. [Bundesliga protocol and results](../research/bundesliga/REPORT.md) |
| Scientific Memory | Preserves source hashes, findings and contradictions. An operator can retrieve the same SciPy finding from both scientific databases. [Evidence index](../docs/evidence/README.md) |
| Computational Scheduler | Checks the CPU reference before selecting a backend. The optional CUDA calibration witness also has a tested CPU fallback. [Scheduler](../scheduler.py) · [Native checks](../optional/odds-observatory/observed/DHR-NATIVE-001-verification.md) |
| Universal Domain Adapter | Accepts explicit outcome labels. The kernel supports binary comparisons as well as football's three outcomes. Each new domain needs its own evidence and validation. [Kernel interface](../kernel.py) |

## Start on the configured Windows workstation

~~~powershell
Set-Location -LiteralPath 'C:\xampp\DRAGONHYDRA-REGENESIS'
.\OddsObservatory.ps1 replay
.\OddsObservatory.ps1 findings
~~~

Replay reads the local SQLite issuance ledger offline. The full Observatory also reads matching PostgreSQL and SQL Server publications. TheSportsDB and Sportmonks are optional, operator-triggered sources with rate-limit handling. Windows Credential Manager holds personal keys. External requests and privileged writes have separate operator controls.

[Architecture and data flow](../docs/ARCHITECTURE.md) · [Instrument registry](../docs/INSTRUMENTS.md) · [Reproduce the checkpoint](../docs/REPRODUCIBILITY.md) · [Screenshots and receipts](../docs/evidence/README.md)
