# Dynamic Probability and Adaptive Uncertainty Laboratory

All three preregistered primary endpoints failed. Davidson had a small negative log-loss difference whose interval crossed zero. The dynamic low-score model had a small positive difference. The adaptive selector selected the entropy-only rule during validation and therefore tied its control. No model or policy was promoted.

## Cohort and information boundary

The Netherlands and Portugal contributed three consecutive CC0 seasons each. The 2023–24 development period had 306 scored matches per league. In 2024–25, 296 eligible first-half observations selected model parameters and 316 second-half observations selected the policy. Selection used only past results available strictly before each fit cutoff. A fixture and its revisions share a stable identity; a revision with availability equal to the cutoff remains withheld.

The 612 test fixtures were projected from the 2025–26 archive using only date and team names. Commit 3b640aaaa68fd8c9b947365a75dc71ed4aeccf71 froze the protocol and all source hashes. Commit 2be9d372d2c5c393397ffc4e04d019a15983fdcd sealed every forecast before decoding test truth. Test states stayed fixed at July 1, 2025. All dates use the reconstructed next-day result publication assumption. Actual per-result publication, revision history and as-issued fixture schedules are unavailable.

Of 612 forecasts, 582 had explicit full-time scores (295 Netherlands, 287 Portugal). The pinned serializer distinguishes a stand-alone reported pair from a named full-time score. Scoring therefore withheld 29 reported-only pairs and one absent score. This is 95.10% scorable coverage; selection or missingness bias remains possible. The first scoring run exposed the alternate schema; the adapter was corrected after consulting the upstream serializer. Neither the original protocol nor the issued forecasts changed. [Upstream score serializer](https://github.com/sportdb/sport.db.v2/blob/05cd553144e3abee172c55a218bdb6d43989c947/document/lib/fbtxt/document/models/score.rb) · [Data and rights](https://github.com/openfootball/football.json/tree/e6744429ee395bc86f247348c6184bb08d4eb361)

## Mathematical instruments

The decisive-strength odds are r = 10^((R_home + 60 − R_away)/400). Ratings start at 1500 and update in same-day batches from decisive scores with K = 20. Both draw families share the conditional decisive home probability r/(1+r) and a five-point draw grid. Constant draw uses p₀. Davidson uses ν√r/(1+r+ν√r), with ν = 2p₀/(1−p₀). Validation chose p₀ = .22 and .26 respectively. [Davidson, 1970](https://doi.org/10.1080/01621459.1970.10481082)

The two scoring rates shrink venue-specific attack and concession means toward league priors with six team and eight league pseudo-games. Static rows carry weight one. Recency weighting uses 2^(−age/h). Rates are clipped to [0.1, 4.5]. Independent Poisson masses are summed on the 0–32 grid; omitted mass must be at most 10⁻¹⁰. Dixon–Coles multiplies cells 00, 01, 10 and 11 by 1−λμρ, 1+λρ, 1+μρ and 1−ρ. Negative corrected cells fail. Both dynamic families selected h = 365 days. Both correction families selected ρ = −.08. This is a regularized rate estimator using the published low-score correction. [Dixon and Coles, 1997](https://academic.oup.com/jrsssc/article-abstract/46/2/265/6990546)

The mixture averages Davidson and dynamic Dixon–Coles. Total variation is half the sum of absolute class differences. Equal-weight Jensen–Shannon divergence is the average component KL to the mixture and also mixture entropy minus mean component entropy. Independent computations differed by at most 5.98e-16 bits. These are two calculations of one signal. Entropy is scaled by log₂(3) for policy comparison. [Lin, 1991](https://doi.org/10.1109/18.61115)

## Confirmatory results

Differences below favor the candidate when negative. The 2,000 paired circular resamples used four-week blocks spanning 41 calendar weeks and both leagues. Each of three endpoints uses a two-sided 98.33% Bonferroni-adjusted interval. The first two contrasts compare predictions on identical fixtures. The third compares selections by the same probabilistic predictor at matched size.

| Endpoint | Difference | Adjusted interval | Required improvement |
| --- | ---: | --- | ---: |
| draw_log_loss | -0.003535 | [-0.010615, +0.002605] | 0.005 |
| dynamic_dc_vs_static_log_loss | +0.001171 | [-0.006309, +0.009023] | 0.005 |
| adaptive_vs_entropy_brier | +0.000000 | [+0.000000, +0.000000] | 0.010 |

## Full test cohort

| Model | Brier | Log loss | Mean draw probability | Observed draw frequency | Draw ECE |
| --- | ---: | ---: | ---: | ---: | ---: |
| constant | 0.56975 | 0.96236 | 0.22000 | 0.22680 | 0.00680 |
| davidson | 0.56795 | 0.95882 | 0.24231 | 0.22680 | 0.01550 |
| dynamic_dc | 0.56811 | 0.95831 | 0.24445 | 0.22680 | 0.01765 |
| dynamic_poisson | 0.56743 | 0.95786 | 0.22771 | 0.22680 | 0.00184 |
| frequency | 0.64229 | 1.06222 | 0.25121 | 0.22680 | 0.02440 |
| mixture | 0.56569 | 0.95508 | 0.24338 | 0.22680 | 0.01658 |
| static_dc | 0.56760 | 0.95760 | 0.23795 | 0.22680 | 0.02844 |
| static_poisson | 0.56708 | 0.95714 | 0.22175 | 0.22680 | 0.00998 |
| uniform | 0.66667 | 1.09861 | 0.33333 | 0.22680 | 0.10653 |

## Abstention and matched controls

The validation-selected rule retained 406 of 582 scored forecasts (69.76%; 219 Netherlands, 187 Portugal). Validation-frozen operating boundaries appear in issued/validation.json. The matched-size columns use the lowest 406 signal values on the test fixture set and are retrospective controls. All policies score the identical mixture wherever their masks overlap.

| Policy | Issued | Rejected | Issued Brier | Rejected Brier | Matched Brier | Matched log loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| adaptive | 406 | 176 | 0.52955 | 0.64905 | 0.52955 | 0.90364 |
| confidence | 405 | 177 | 0.52898 | 0.64967 | 0.52974 | 0.90396 |
| entropy | 406 | 176 | 0.52955 | 0.64905 | 0.52955 | 0.90364 |
| entropy_gap | 435 | 147 | 0.57846 | 0.52790 | 0.58390 | 0.98149 |
| hash | 412 | 170 | 0.56574 | 0.56557 | 0.56415 | 0.95229 |
| js | 435 | 147 | 0.57846 | 0.52790 | 0.58390 | 0.98149 |
| tv | 439 | 143 | 0.58013 | 0.52134 | 0.58605 | 0.98425 |

The hash control uses only the fixture identifier and protocol salt. Ranking all test fixtures to match coverage is available only in retrospective evaluation. Every prefix for all seven ranked policies is recorded in results/risk-coverage.json. Both log loss and Brier are present, including at full coverage.

## Calibration strata

The table shows the mixture on prespecified marginal strata. results/strata.json also includes all models, joint league/period/strength cells, counts, five draw-reliability bins and empty groups. These subgroup estimates are descriptive. No subgroup selected the operating rule.

| Stratum | n | Brier | Log loss | Predicted draw | Observed draw |
| --- | ---: | ---: | ---: | ---: | ---: |
| nl/all/all | 295 | 0.57906 | 0.97563 | 0.23618 | 0.23729 |
| pt/all/all | 287 | 0.55194 | 0.93396 | 0.25078 | 0.21603 |
| all/early/all | 284 | 0.56130 | 0.94952 | 0.24346 | 0.22887 |
| all/late/all | 298 | 0.56987 | 0.96038 | 0.24330 | 0.22483 |
| all/all/low | 204 | 0.64496 | 1.06720 | 0.26587 | 0.26471 |
| all/all/mid | 249 | 0.60155 | 1.00699 | 0.24965 | 0.23695 |
| all/all/high | 129 | 0.37110 | 0.67758 | 0.19571 | 0.14729 |

## Reproducibility

Run DynamicLab.ps1 show, test, verify or replay from the project root. The issue and score actions validate the existing sealed material. SOURCE-MANIFEST.json holds every source URL, license, Git blob, SHA-256, byte count and local observation time. Per-forecast receipts and eventual truth receipts occupy separate files. The engineering receipt records commands, stream hashes, exit codes, measured test counts and known failures. The 17 private donor copies were statically reviewed and rehashed. No donor program was activated.

The original Observatory and both Bundesliga artifact hashes verified before and after this run. No Bundesliga fixture, parameter or result was used for fitting, validation or testing. Independent as-issued shadow validation, including a pregame schedule ledger and known result publication times, remains a promotion requirement.
