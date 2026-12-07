# DragonHydra Odds Observatory (REGENESIS)

DragonHydra is a local-first scientific forecasting platform for comparing football models, checking probabilities against independent instruments, and tracing results to sealed evidence. The Observatory supports offline replay and inspection of forecasts.

The prospective ledger seals each forecast before kickoff. PostgreSQL and SQL Server hold matching scientific records, while a local SQLite ledger supports offline verification. Later evaluations are appended separately.

TheSportsDB and Sportmonks Football V3 are optional, operator-triggered evidence sources. Personal API credentials are stored in Windows Credential Manager. Each source observes rate limits. External provider requests and privileged writes require human authorization.

At the verified Windows checkpoint, the working tree was clean. All 106 regression tests and seven native-window checks passed, including validation of all 32 Sportmonks category combinations. Replay verified 180 sealed model forecasts across 18 fixtures.

From the configured Windows workspace, run `.\OddsObservatory.ps1 findings` to open the Observatory or `.\OddsObservatory.ps1 replay` to verify the ledger offline.

[Observatory guide](../optional/odds-observatory/README.md) · [Verification report](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-VERIFICATION.md) · [Scientific method](../SCIENTIFIC-METHOD.md)
