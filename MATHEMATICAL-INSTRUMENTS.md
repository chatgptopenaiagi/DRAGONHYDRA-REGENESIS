# Mathematical reference instruments

| Instrument | Convention and test oracle |
| --- | --- |
| Conditional and Bayesian probability | P(A given B) = P(A and B) / P(B). A binary posterior divides prior-weighted likelihood by total evidence. Zero evidence is undefined. |
| Poisson | P(k) = exp(−λ) λ^k / k! with exact degeneracy at λ = 0. Check P(2 given λ=2) against 2 exp(−2). |
| Dixon–Coles | Multiply the independent low-score cells (0,0), (0,1), (1,0), (1,1) by 1−λμρ, 1+λρ, 1+μρ and 1−ρ. Reject a negative cell or omitted grid mass above 10⁻⁸. Normalize the retained grid for H/D/A. |
| Elo | Expected score is the logistic transform at base 10 and scale 400. Each pairwise update conserves rating. Expected score is distinct from a three-way win probability. |
| Monte Carlo | Use an isolated seeded categorical sampler. Repeatability is checked alongside empirical agreement with the input distribution. |
| Ordinary least squares | Fit an intercept and slope for paired samples. Constant predictors have undefined slope. |
| Brier and log loss | Sum the squared errors across all classes for each observation. Natural-log loss is −ln(p of outcome). An impossible realized outcome has infinite loss. |
| Entropy | Sum −p log₂(p), taking the contribution at zero as zero. |
| Calibration | Equal-width probability bins, frequency and count per occupied bin, weighted absolute gap. The fixture evaluates Home versus all other outcomes. |
| Uncertainty | Wilson 95% score interval for the observed Home frequency. This interval estimates a population frequency under binomial assumptions. |
| Odds and blending | Reciprocal decimal odds give implied mass. Overround is their sum minus one. Divide by the total for a normalized reference vector. Convex ensembles require normalized weights and vectors. |
| Disagreement and sensitivity | Total variation is half the summed absolute difference between model vectors. Perturb the Home scoring rate by 0.1 and re-evaluate Home probability. |

The historical adapter uses decimal percentage points. The allowable total error is 0.15 points for three figures displayed to one decimal place. The per-label comparison tolerance is 0.05 points. Mathematical model vectors use probabilities in [0,1] and absolute normalization tolerance 10⁻¹². The fixed Dixon–Coles correlation is a demonstration parameter. No fit to the archived real matches is claimed.
