# Verification evidence

These are original checkpoint artifacts. The screenshots record what the operator could see. The receipts identify the inputs, observations and numerical checks.

| Artifact | What to inspect | Check against |
|---|---|---|
| [Liverpool Odds & Predictions](liverpool-offline-window.png) | Two synthetic fixtures, quota metadata, three labeled probabilities and the missing-market case. | `log_hashes` in the [Liverpool engineering receipt](../../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-RECEIPT.json) |
| [Cognitive & findings](integrated-workspace.png) | A selected SciPy finding, database counts and the cancellation contradiction. | `sha256` in the [native engineering receipt](../../optional/odds-observatory/observed/DHR-NATIVE-001-receipt.json) |
| [API Integration Center](api-settings.png) | Provider selection, empty credential field and local-only status after removal. | Same native engineering receipt |
| [Finding in the launched application](production-workspace.png) | The SQL Server finding and receipt hash visible in the production window. | Same native engineering receipt |
| [Canonical SciPy receipt](scipy-calibration-eight.json) | Eight-row binary Brier score 0.2 and OLS slope 0.833333333333333. The translation probe recorded raw variance 0 and centered variance 2. | `approved_finding.id` in the native engineering receipt |

The SciPy file's SHA-256 is `46bf7556e109b91b7268177775b4917d7bcd54c94b2abb37b17cc32564bd61f7`. The synthetic calibration input has SHA-256 `4d59a1804c06656f74060736385177beacc77e307f136ae0c8e4b77a3c5fd3df`. The database read-back and numerical discrepancy are described in the [native verification report](../../optional/odds-observatory/observed/DHR-NATIVE-001-verification.md). [Verify the bytes locally](../REPRODUCIBILITY.md)

Additional screenshots already in the repository show the [prospective fixture viewer](../../research/pfo/observatory.png), [Scientific Instrument Center](../../research/fusion/observed/acceptance/center.png), [cross-engine verification](../../research/fusion/observed/verification.png) and [Engineering Commander](../../research/commander/observed/final-commander.png).
