# Machine Learning Final Project: Discussion Notes and Action Items

**Date:** November 22, 2026  
**Project:** Satellite Mean Motion Prediction Using XGBoost  
**Status:** Planning and follow-up

## 1. Research objectives

Evaluate whether the XGBoost models predict satellite mean motion more accurately than a simple
persistence baseline.

The analysis should establish:

- Whether XGBoost improves average prediction accuracy.
- Whether it improves predictions for difficult or unusual cases.
- Whether observed improvements are statistically significant.
- Whether adding space-weather and clustering features improves performance beyond the orbital-only
  M0 model.
- Whether additional hyperparameter tuning improves generalization.

## 2. Action items

### A. Compare persistence against XGBoost M0

- [ ] Verify that both models use identical test observations, forecast horizons, and evaluation
  units.
- [ ] Compare MAE (Mean Absolute Error) and RMSE (Root Mean Squared Error).
- [ ] Calculate and interpret P90 and P99 prediction-error percentiles.
- [ ] Identify where XGBoost performs better or worse than persistence.
- [ ] Quantify improvements as absolute and percentage changes.
- [ ] Document practical implications for satellite mean motion forecasting.

**Concepts to understand:**

Persistence assumes the last observed mean motion remains unchanged at the prediction target time.
XGBoost M0 predicts the change in satellite mean motion over approximately 24 hours using orbital
characteristics from the input observation. The predicted future mean motion can be reconstructed by
adding the predicted change to the current mean motion.

Assuming P90 and P99 refer to absolute prediction errors:

- **P90:** 90% of predictions have an absolute error at or below this value.
- **P99:** 99% have an absolute error at or below this value, making it useful for studying extreme
  prediction errors.

Lower values are preferable for both. However, the exact definitions used in our evaluation code
must be confirmed.

### B. Review statistical significance and hypothesis testing

- [ ] Refresh understanding of null and alternative hypotheses.
- [ ] Review p-values, significance thresholds, and confidence intervals.
- [ ] Understand Student's t-test and the distinction between paired and independent-sample tests.
- [ ] Determine an appropriate statistical comparison for our forecasting models.
- [ ] Account for time-series dependence and repeated satellite observations.
- [ ] Report statistical significance separately from the practical magnitude of improvements.

**Proposed hypothesis for M0:**

- **H0 (null hypothesis):** XGBoost M0 and persistence have equal expected absolute prediction
  error.
- **H1 (alternative hypothesis):** XGBoost M0 has lower expected absolute prediction error.

For matched observations, define:

`difference = |XGBoost error| - |Persistence error|`

A negative mean difference favors XGBoost.

A paired t-test may provide a starting point, but its assumptions must be examined. Satellite
observations and forecasting errors may be temporally correlated. Block bootstrap confidence
intervals or a time-series-aware forecast comparison test may be more appropriate.

**Important:** A statistically significant result does not automatically mean a practically
important improvement.

### C. Tune XGBoost hyperparameters

- [ ] Record the existing XGBoost configuration and baseline performance.
- [ ] Experiment with learning rate, number of trees, tree depth, and minimum child weight.
- [ ] Experiment with row and feature subsampling.
- [ ] Evaluate L1/L2 regularization.
- [ ] Use randomized or automated hyperparameter search rather than arbitrary combinations.
- [ ] Apply early stopping using validation data.
- [ ] Compare tuned and untuned configurations using the same evaluation methodology.
- [ ] Record the best settings and their reproducibility information.

**Computational resources:** Substantial CPU and RAM are available, so more extensive tuning is
feasible.

Nevertheless, additional computation cannot compensate for data leakage or overfitting.
Hyperparameters should be selected using chronological training/validation splits, with the final
test set reserved for final evaluation.

### D. Generate plots and visual comparisons

- [ ] Create a performance comparison chart for persistence and XGBoost M0, including MAE, RMSE,
  P90, and P99.
- [ ] Plot distributions of absolute errors, including an expanded view of the worst-performing
  predictions.
- [ ] Plot actual versus predicted mean motion for representative test periods.
- [ ] Create a paired error comparison plot showing which observations each model predicts more
  accurately.
- [ ] Compare M0 against the additional XGBoost variants M1–M5.
- [ ] Investigate errors by environmental regime, satellite, or prediction interval where
  appropriate.
- [ ] Add readable labels, units, legends, captions, and explanations to all final figures.

### E. Write and interpret the results

**Primary writing responsibility:** Explain the findings rather than merely report metric values.

Suggested progression:

1. Describe the persistence baseline and XGBoost M0.
2. Present their numerical results.
3. Explain what each metric measures.
4. Discuss typical performance versus tail performance (P90/P99).
5. Explain the magnitude and statistical strength of observed differences.
6. Discuss the effects of additional input features and hyperparameter tuning.
7. Identify limitations, unexpected results, and possible explanations.

Do not assume that XGBoost is inherently superior. If the persistence model performs better, that is
an important result that needs interpretation.

## 3. Proposed results table

| Model | MAE | RMSE | P90 | P99 |
| --- | --- | --- | --- | --- |
| Persistence | TBD | TBD | TBD | TBD |
| XGBoost M0 | TBD | TBD | TBD | TBD |
| XGBoost M0 (tuned) | TBD | TBD | TBD | TBD |
| XGBoost M1–M5 | TBD | TBD | TBD | TBD |

All four error metrics should include their units, presumably rev/day for mean motion, and use
consistent definitions.

Additional columns or tables can report percentage improvement, confidence intervals, sample sizes,
and significance-test results.

## 4. Questions to resolve

- What exactly do P90 and P99 represent in the existing implementation: absolute errors, signed
  errors, or another quantity?
- What forecast horizons and evaluation samples are being used?
- What is the appropriate statistical test given the time-series structure of the dataset?
- How many observations are available for reliable P99 estimation?
- Which XGBoost hyperparameters have already been tested?
- Are all model variants using consistent training, validation, and test partitions?
- Who is responsible for producing each analysis and plot?
- Which results will be included in the paper versus the oral presentation?

### Forecast Horizons and Delayed Environmental Effects

The primary experiments use an approximately 24-hour forecasting horizon as an initial, consistent
prediction task. This horizon was selected for experimental feasibility and target availability, not
because a 24-hour delay has been established as optimal for modeling space-weather effects.

Thermospheric density and orbital drag can respond to changing environmental conditions over
different timescales. Consequently, a single environmental observation at the input epoch may not
capture the recent activity most relevant to subsequent orbital evolution.

Potential supplementary experiments include lagged environmental measurements, trailing-window
averages and maxima, and comparisons across multiple forecast horizons (such as 6, 24, and 72
hours).

Historical feature construction must avoid future information, and any choice of time windows or
forecast horizons based on model performance must use training and validation data rather than the
final test set.

**Decision pending:** Determine whether these sensitivity analyses are feasible within the project
timeline or should be documented as future research.

## 5. Recommended order of execution

**Priority 1: Establish trustworthy comparisons.** Confirm persistence and M0 evaluation
consistency, metric definitions, and data splitting.

**Priority 2: Understand existing results.** Calculate the comparison metrics and determine where
each model succeeds or fails.

**Priority 3: Perform statistical analysis.** Define hypotheses, select appropriate methods, and
quantify uncertainty.

**Priority 4: Optimize XGBoost.** Tune hyperparameters without compromising the evaluation
methodology.

**Priority 5: Compare all variants.** Evaluate M0–M5, generate final plots, and identify substantive
findings.

**Priority 6: Complete the paper.** Convert the findings into a coherent Results and Discussion
section supported by figures, tables, and statistical evidence.

## 6. Completion criteria

The analysis is ready for the final paper when we can answer:

**Does XGBoost meaningfully outperform persistence, under what conditions, by how much, and how
confident are we in that conclusion?**

Every major claim should be supported by a reproducible result, not simply an observation that one
model's reported score is better.
