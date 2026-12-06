# Mathematical instruments and findings

The six descriptive endpoints for the five integers agreed in PostgreSQL 18.6 and SQL Server 16.0.1000.6. Both returned 5, 3, 2.5, 2, 1.5811388300841898 and 1.4142135623730951. Their independently retrieved binary64 values had maximum absolute difference zero. Pavel reported a displayed difference of 10⁻¹⁶ in a separate manual run. The report preserves both observations and their precision.

## Independent experiments

| Synthetic comparison | Observations |
| --- | --- |
| Eight probabilities with binary outcomes | Mean Brier loss 1/5, OLS slope 5/6 and mean natural log loss 0.5782001863575766. The keyed CSV from each database matched the frozen fixture byte for byte. |
| Five paired observations | Sample covariance 2, Pearson correlation and OLS slope 0.8. The population and sample variance calculations use different denominators. |
| Probability and posterior inference | Binomial mass P(X=2) for four trials at p=1/4 is 27/128. Four successes in eight trials update Beta(2,3) to Beta(6,7), with mean 6/13 and variance 3/169. |
| Entropy and optimization | Bernoulli(1/2) entropy is log(2) nats. The numerical minimizer of expected Brier loss at event rate 3/8 is 3/8. Nonlinear fits recovered the synthetic exponential curve with amplitude 2 and rate 0.25. |
| Seeded Monte Carlo | All three numeric engines counted 1,504 events in 4,096 common integer draws. The realized fraction was 0.3671875 against a theoretical 0.375. A common stream checks implementation parity. It supplies one simulation replicate. |
| Exact algebra | Maxima and SymPy independently returned zero derivative residual, curvature 2 and integrated excess risk 1/6 on the unit square. Both returned exact fractions 1/5 and 5/6. |
| Temporal degradation | A model fit on the first 12 synthetic observations had MAE 0.07319347 on the next six, and 3.04195804 after an imposed level shift on the final six. gretl agreed with a rational Python calculation. An independent synthetic ARIMA(1,0,0) and GARCH(1,1) runtime probe fit 160 observations, with 20 reserved and no out-of-sample ranking. |
| Native and accelerated paths | Compiled x64 C++ queried SQL Server through ODBC. CUDA used eight double-precision threads and 320 bytes of explicit device buffers, followed by a host reduction. All calibration tolerances passed. Process startup is included in timings. These fixtures establish arithmetic parity only. |

SciPy, R and Octave each passed 21 registered numeric endpoints. Maximum absolute errors were respectively 3.33e-16, 2.22e-16 and 3.06e-12. The receipt gives per-engine values and endpoint-specific tolerances. Base R performed the actual fits. Installed R packages include stats, boot and MASS. Octave 11.3.0 has 55 installed package directories, including statistics, database, optim, symbolic and tsa. Package presence establishes potential interfaces. CSV input and actual batch computations establish the verified interfaces.

## Contradiction observatory

Translating the five integers by 10⁹ leaves population variance equal to 2. SciPy/NumPy, R and Octave each returned **0** for the raw second-moment difference and **2** for centered variance. Subtracting two nearly equal values around 10¹⁸ loses the small difference in binary64. A permanent test checks all three observed contradictions. Other tests detect swapped outcome associations, missing or nonfinite endpoints, sample/population reversal, fractional labels and contamination of early errors by a later synthetic shift.

The four-point risk–coverage curve retains confidence ties together. At 25% coverage its Brier risk is 0.01; at full coverage it is 0.2. The curve is nonmonotone in this deliberately tiny fixture. The calibration diagram has two observations per bin. Neither supports selecting a real forecasting policy.

## Visualization and limits

The four-panel figure and CSV files carry the binomial mass, observed calibration, posterior uncertainty and selective risk. Blender rendered the 1,089-vertex, 1,024-face Brier surface. Gold marks the calibrated path p=q. Godot read eight fixture probabilities into native controls and recomputed the loss headlessly. A separate native interactive scene changes p and q and displays the excess risk. LabPlot 2.12.1-1 opened a process and a window. The documented CLI export returned exit 1 and produced no PNG. The window title did not confirm CSV ingestion. The project supplies interoperable CSVs and independently rendered figures. [LabPlot command-line documentation](https://docs.labplot.org/en/command_line.html)

The first Maxima adapter treated an unsimplified expression for 2 as different text. Applying exact rational simplification made the symbolic check representation-independent for this identity. The first Blender render exceeded the 45-second bound; a bounded retry produced a PNG. The logs preserve these development observations. gretl offered documented ARIMA and GARCH commands and executed both against synthetic data. [gretl command reference](https://gretl.sourceforge.net/gretl-help/cmdref.html) · [Maxima manual](https://maxima.sourceforge.io/docs/manual/maxima_singlepage.html)
