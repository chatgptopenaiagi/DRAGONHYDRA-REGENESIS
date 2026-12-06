# Bundesliga disagreement gate · DHR-BL-001

The registered gate failed. It issued 96 of 153 forecasts (62.75%), below the 65% requirement, and retained fixtures with higher average losses. The score model alone had the lowest full-holdout losses. These observations concern the reconstructed 2018–19 Bundesliga season. A shadow cohort with actual publication clocks is outstanding.

## Protocol and cohort

Commit 10c4d2a80ded36b785f758be8479846774ee731c froze the protocol before any model scoring. The earlier recovery checkpoint had counted the source fixtures and their aggregate outcomes. All 306 source fixtures came from one CC0 season. The 153 fixtures through December 2018 seeded the expanding histories. All 153 scheduled January–May 2019 holdout fixtures had scores by the reconstructed scoring cutoff. Every fixture on a day saw the same prior-date history. An initial score became eligible the next day. Each revision has a separate eligibility date. The archive was observed locally in 2026. Historical publication times and the original schedule revisions remain unknown. [Frozen upstream data](https://raw.githubusercontent.com/openfootball/football.json/e6744429ee395bc86f247348c6184bb08d4eb361/2018-19/de.1.json)

The rating model uses a Davidson three-way tie term and sequential Elo updates batched by date. The score model shrinks venue-specific attack and defense rates before summing independent Poisson cells. Their equally weighted ensemble issues when their total variation is at most 0.10. Both models learn from the same historical matches; their statistical errors may be dependent. [Davidson, 1970](https://doi.org/10.1080/01621459.1970.10481082)

## Same-fixture model comparison

Each column pair uses identical fixture IDs for all five models. Lower scores are better. The gate changes which ensemble forecasts are issued; probabilities on shared rows are identical.

| Model | All Brier | All log loss | Issued Brier | Issued log loss | Withheld Brier | Withheld log loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| uniform | 0.66667 | 1.09861 | 0.66667 | 1.09861 | 0.66667 | 1.09861 |
| frequency | 0.64500 | 1.06652 | 0.65140 | 1.07608 | 0.63424 | 1.05041 |
| elo | 0.58508 | 0.98458 | 0.61665 | 1.02812 | 0.53192 | 0.91125 |
| poisson | 0.57186 | 0.96678 | 0.61725 | 1.03023 | 0.49541 | 0.85993 |
| ensemble | 0.57444 | 0.97036 | 0.61563 | 1.02735 | 0.50508 | 0.87438 |

## Uncertainty and calibration

Paired circular two-week blocks resampled 18 calendar weeks 2,000 times. Whole weeks carried fixture outcomes, paired predictions and gate membership together. Each interval below had 2,000 defined replicates. The 95% percentile limits describe uncertainty within this season; repeated teams and a single league constrain generalization.

| Contrast | Estimate | Lower | Upper |
| --- | ---: | ---: | ---: |
| coverage | 0.62745 | 0.53731 | 0.70002 |
| frequency_brier | -0.03577 | -0.06811 | -0.00097 |
| frequency_log_loss | -0.04873 | -0.09204 | -0.00174 |
| selection_brier | 0.04119 | 0.00579 | 0.08000 |
| selection_log_loss | 0.05699 | 0.00783 | 0.11179 |
| uniform_brier | -0.05104 | -0.10416 | 0.01092 |
| uniform_log_loss | -0.07126 | -0.14739 | 0.01832 |

The ensemble cleared both improvement thresholds against frequency on the retained rows. Both intervals against uniform included zero. Retained minus all-fixture ensemble loss was positive on both metrics. This last contrast uses overlapping populations and measures the effect of selection. A gate that withholds hard fixtures would need negative values.

| Ensemble calibration | Fixtures | Home ECE | Draw ECE | Away ECE | Macro ECE |
| --- | ---: | ---: | ---: | ---: | ---: |
| all | 153 | 0.08370 | 0.02623 | 0.04157 | 0.05050 |
| rejected | 57 | 0.09767 | 0.06635 | 0.08238 | 0.08213 |
| retained | 96 | 0.07939 | 0.00241 | 0.03821 | 0.04000 |

The read-only JSON view includes the per-class probability bins, counts, forecast means and observed frequencies for every model. Small bins have substantial sampling noise.

## Exploratory sensitivity

| Total variation cutoff | Issued | Coverage | Ensemble Brier | Ensemble log loss |
| ---: | ---: | ---: | ---: | ---: |
| 0.05 | 49 | 32.03% | 0.60910 | 1.01763 |
| 0.15 | 134 | 87.58% | 0.59952 | 1.00500 |
| 0.20 | 149 | 97.39% | 0.57508 | 0.97133 |

These exploratory thresholds did not replace the registered primary cutoff. A future study could condition on forecast sharpness to test whether agreement concentrates close contests. This explanation remains a hypothesis.

## Reuse and verification

The SQLite index has one experiment, 153 fixture receipts and 2,295 outcome-keyed probabilities. Export uses immutable, read-only SQLite access. Independent SQL aggregation reproduced both losses for every model and mask within 10⁻¹². The original contradiction engine checked 765 labeled distributions across the SQLite round trip. Separate hashes cover as-issued forecasts and later scoring observations. A read-only view consumer can select gate = ISSUED and ignore the later truth fields.

The PowerShell test action passed all 72 original tests and 27 new tests. New coverage includes same-day contamination, future revisions, later outcomes, missing data, swapped labels, invalid scores, rating symmetry, manual shrinkage calculations and SQLite integrity. Two fresh PowerShell processes returned exactly the frozen view bytes. A repeated build verified the existing snapshot.

Run from the project root using Research.ps1 show, test, verify or replay. The build action seals a new missing v1 snapshot atomically or verifies the existing one. The frozen artifacts are research/bundesliga/v1/experiment.sqlite3 and research/bundesliga/v1/observatory.json. The original observatory still reproduces its nine receipts.

## Capability limits

The reference interpreter had neither DuckDB nor PyArrow. Anaconda base exposed PyArrow but lacked DuckDB. No DuckDB CLI or native module was found in the checked PATH, bundled runtime, standard conda-env or package-manager locations. A frozen Parquet/DuckDB benchmark remains unperformed. No other project environment was used. SQLite supplies the measured working index. PostgreSQL had no independently established least-privilege connection. Rust and CUDA acceleration were unnecessary for this bounded CPU replay. Godot remains an optional downstream consumer.
