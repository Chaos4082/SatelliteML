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

## 7. Research Limitations, Decisions, and Follow-Up Analyses

**Updated:** November 24, 2026  
**Status:** Living research register

This section preserves methodological limitations, unresolved questions, and possible supplementary
analyses identified during the orbital-only M0 review.

Items are not automatically commitments to additional experiments. Changes to data eligibility,
model selection, or evaluation policy require separate justification and review.

### 7.1 Data provenance and quality

| ID | Finding or limitation | Current decision | Follow-up |
| --- | --- | --- | --- |
| DQ-01 | TLE epoch is not verified publication or availability time. | Describe forecasting as retrospective and epoch-aligned, not operationally validated. | Investigate availability information if feasible. |
| DQ-02 | Canonical v1 selects one representative per exact NORAD/epoch key using parse status, checksum status, and source-pair tie-breaking. | Preserve canonical v1 and its documented selection policy. | Add representative-selection regression tests and independent output verification. |
| DQ-03 | Some source records have missing checksums; canonical selection does not guarantee orbital accuracy. | Do not automatically treat missing checksums as proof of invalidity. | Quantify the influence of checksum status on matched samples. |
| DQ-04 | The source audit identified 20 angular-range warnings involving exactly 360 degrees. The current exporter accepts those values, but v1 retains historical flags. | Do not filter canonical v1 using `orbital_physical_ok` alone. | Consider a new version if corrected flags become necessary. |
| DQ-05 | The source audit identified 94 exact-epoch groups with mean-motion disagreement of at least 0.001 rev/day. | Preserve disagreement diagnostics. | Examine whether representative selection materially affects forecasting labels. |
| DQ-06 | The source audit identified 848,457 consecutive distinct-epoch gaps shorter than one second. | Preserve distinct timestamps in canonical v1. | Investigate near-coincident observations and their effect on sampling. |
| DQ-07 | NORAD 66549 contains a large discontinuity in recorded orbital estimates, strongly influencing test RMSE. The anomalous December 11 observation was traced to source pair 19317992. Exactly one original source record exists at that NORAD/epoch key, so canonical representative selection did not create the discrepancy. | Retain the observation in the primary evaluation. Its checksum and parsing checks pass, but orbital consistency remains unresolved. | Investigate possible source-catalog or object-association explanations. Report post-hoc sensitivity separately. |
| DQ-08 | NORAD 66917–66920 exhibit synchronized early orbital-estimate discontinuities on December 6, 2025. All four initially share the same epoch, mean motion (15.229188 rev/day), and inclination (51.9094°). Approximately eight hours later, their mean motions are near 14.06 rev/day. The initial records pass checksum checks but carry historical physical-range warnings. Their initial international designators are 25286C–F; at least one subsequent designation transition is visible. | Preserve all observations in the original evaluation. Treat common source-generation, initial-estimate revision, or cataloging explanations as hypotheses rather than established causes. | Document the shared pattern and unresolved provenance. Investigate further only if a defensible quality-policy decision requires it. |

### 7.2 Forecast-pair construction and statistical dependence

| ID | Finding or limitation | Current decision | Follow-up |
| --- | --- | --- | --- |
| FP-01 | Input sampling selects at most one eligible observation per NORAD object per UTC hour. | Preserve the current rule. Full-dataset validation found zero duplicate hourly input groups. A source-based check of 197 sampled inputs found zero incorrect selections. | Verification of earliest eligible source selection is sampled rather than exhaustive. |
| FP-02 | Targets are selected nearest to 24 hours within a 23–25-hour window. | Preserve the matching rule. A deterministic source-based check passed for 197 sampled pairs, including 82 cross-month pairs, with zero selection failures. | Verification is sampled rather than exhaustive; retain this limitation when reporting results. |
| FP-03 | The published dataset reports 58,123 excess uses of target keys beyond distinct `(norad_id, target_epoch)` keys. | Allow target reuse under the documented matching procedure. | Account for sample dependence in statistical inference. |
| FP-04 | Frequently observed objects contribute more samples to aggregate metrics. | Retain pair-weighted evaluation as the initial baseline. | Compare with per-object performance summaries. |
| FP-05 | Forecast pairs require an eligible future observation, so sample coverage is not uniform across objects or time. | Document the matched-sample population. | Analyze matching coverage and possible selection bias. |
| FP-06 | Pairs crossing chronological train/validation/test boundaries are excluded. | Preserve chronological separation. | Retain boundary checks and document resulting coverage loss. |

### 7.3 Model evaluation and interpretation

**Model configuration history.** EV-01 and EV-07 through EV-10 document the initial 500-round M0
experiment. EV-11 documents the subsequent M0 configuration, which selected iteration 1,173 under a
1,500-round ceiling.

The final M0–M5 comparison used 100 rounds of early-stopping patience. M1–M5 stopped below the
original 1,500-round ceiling. M0 was refit with a 3,000-round ceiling, stopped after 1,587 rounds,
and selected zero-based iteration 1,486. Validation MAE determined the boosting iteration used for
each model's test predictions.

| ID | Finding or limitation | Current decision | Follow-up |
| --- | --- | --- | --- |
| EV-01 | On 1,333,191 held-out test pairs, XGBoost M0 reduces aggregate MAE by 55.24% relative to persistence. However, persistence has the lower absolute error on 54.76% of pairs, versus 45.24% for M0. The mean paired absolute-error difference (M0 minus persistence) is -0.00063435 rev/day, while the median is +0.00000426 rev/day. | Report both aggregate improvement and pairwise win proportions. These descriptive findings do not establish statistical significance because forecasting pairs are dependent. | Examine per-object performance, the distribution of paired error reductions, and dependence-aware uncertainty estimates. |
| EV-02 | Test RMSE is strongly influenced by extreme recorded changes. | Preserve unfiltered test metrics as primary results. | Report sensitivity analyses separately, without post-hoc exclusions becoming official results. |
| EV-03 | The initial 500-round M0 reached its boosting limit at iteration 499. An extended configuration permitting 1,500 rounds reached its best iteration at 1,173 and improved validation MAE from approximately 0.000381 to 0.000367 rev/day. | Select the extended configuration as the reference M0 based on validation MAE. Retain the initial configuration as a historical experiment. | Use the selected configuration consistently in subsequent M0–M5 comparisons and preserve the test-set exploration limitation. |
| EV-04 | Repeated observations, target reuse, and temporal correlation violate simple independence assumptions. | Do not assume individual pairs are independent statistical replicates. | Consider object-aware or temporally blocked confidence intervals and paired comparisons. |
| EV-05 | Additional weather and clustering models may have different matching coverage. | Require comparable eligible samples for the primary M0–M5 comparison. | Define a common evaluation population before comparing model variants. |
| EV-06 | The existing test period has been inspected during exploratory diagnostics. | Transparently record exploratory use of test results. | Avoid repeatedly tuning choices against that period; qualify final generalization claims. |
| EV-07 | Among 27,476 test-set catalog objects, M0 has lower per-object MAE for 45.52%, while persistence is better for 54.48%. Equal-object average MAE is approximately 0.000565 rev/day for M0 versus 0.001125 for persistence. Restricting to 22,339 objects with at least 20 pairs produces a similar pattern: M0 wins for 46.04% of objects. | Retain pair-weighted metrics as the primary evaluation and report equal-object results as supplementary descriptive analysis. | Quantify the magnitudes of paired wins and losses, then consider dependence-aware confidence intervals. |
| EV-08 | On the held-out test pairs, M0 wins 45.24% of individual predictions but has an average winning margin of 0.00161657 rev/day, compared with 0.00017722 rev/day when persistence wins. M0's average winning margin is approximately 9.1 times larger. The summed winning and losing margins reconcile with the observed 0.00063435 rev/day MAE reduction. | Interpret M0's aggregate advantage as larger gains on winning predictions outweighing more frequent, smaller losses. Do not infer that all large orbital changes are predicted accurately. | Quantify uncertainty and investigate the distribution of improvements if needed. |
| EV-09 | An object-cluster bootstrap using 2,000 replicates and 27,476 test-set NORAD objects produced a 95% percentile interval of [0.00059949, 0.00066988] rev/day for the pair-weighted M0 MAE reduction. The observed reduction was 0.00063435 rev/day. | Report this as exploratory object-composition uncertainty. The interval excludes zero, but it holds the fitted model and test period fixed and does not account fully for shared temporal events or future-period variation. | Examine temporal stability descriptively before concluding the M0 evaluation. |
| EV-10 | The original M0 reduces test MAE relative to persistence in all nine nonoverlapping seven-day blocks beginning November 1, 2025. Relative reductions range from 45.90% to 65.10%. The largest improvement occurs in the block beginning December 20. The pair-weighted block results reconcile with the original overall MAE reduction of 0.00063435 rev/day. | Treat this as descriptive evidence of temporal consistency within the held-out November–December 2025 period. Preserve all unfiltered observations and the original model configuration. | Do not infer performance across future years or operational availability from this single test period. |
| EV-11 | The validation-selected M0 achieves test MAE of approximately 0.000495 rev/day versus 0.001148 for persistence, a 56.85% reduction. M0 wins 47.50% of individual test pairs and has lower per-object MAE for 51.27% of 27,476 represented catalog objects. The object-cluster bootstrap 95% percentile interval for absolute MAE reduction is [0.00061755, 0.00068878] rev/day. MAE reduction remains positive in all nine seven-day test blocks, ranging from 47.98% to 66.55%. | Adopt the validation-selected 1,500-round-maximum configuration as the M0 reference. Preserve the original 500-round results as historical findings. Treat bootstrap and temporal results as descriptive robustness analyses, not proof of operational generalization. | Use the selected M0 configuration for controlled comparisons with environmental and clustering-enhanced models, subject to a common evaluation population and defensible weather-alignment policy. |
| EV-12 | The original preceding-hour weather alignment exposes 91.2526% of training forecast pairs and 90.6768% of validation forecast pairs to nominal future environmental measurement information. | Retain the original alignment and M1 results as historical experiments. Exclude M1 v1 from final model selection. | Document the measurement cadence problem and distinguish nominal measurement timing from operational availability. |
| EV-13 | The completed-interval alignment policy removes all identified nominal future-measurement violations while preserving all 6,843,349 original forecast pairs. | Adopt `weather_states_2025_v2` and `forecast_weather_2025_v2` for subsequent environmental forecasting experiments. Preserve missing measurements rather than dropping forecast pairs. | Require clustering features to use the same environmental-state representation. |
| EV-14 | Historical M0 and M1 v1 results were reproduced. Original forecasting columns and five hourly environmental predictors were verified to be exactly equal between weather dataset versions. | Retain the established XGBoost settings and common forecasting population. Attribute the intended input differences to the revised alignment of Kp, ap, and F10.7. | Use these reproduced configurations as reference models for M2–M5. |
| EV-15 | M1 v2 achieves validation MAE of approximately 0.00038437 rev/day, improving on M1 v1 by 8.7079% while underperforming M0 by 4.7046%. | Conclude that corrected raw weather improves upon the historical representation but has not demonstrated incremental aggregate predictive value beyond orbital features. | Investigate alternative environmental representations through K-Means and FCM. |
| EV-16 | M1 v2 outperforms M1 v1 in all nine weekly validation blocks, but M0 outperforms M1 v2 in all nine blocks. M1 v2 improves upon M0 for 40.22% of forecast pairs and 28.68% of validation satellites. | Report aggregate, paired, satellite-level, and temporal results together. Treat temporal consistency as descriptive rather than evidence of independent weekly replicates. | Extend comparable diagnostics to all final forecasting configurations. |
| EV-17 | The original environmental clustering pilot fits preprocessing and cluster centers using observations from the complete 2025 dataset. Candidate evaluation and final fitting also differ in some preprocessing and initialization settings. | Preserve the original clustering notebook as exploratory evidence. Require a revised training-only clustering experiment with consistent preprocessing and documented configuration selection. | Validate revised clustering artifacts before incorporating them into supervised forecasting. |
| EV-18 | Both the orbital-only baseline investigation and original environmental clustering pilot involve prior exposure to the November–December evaluation period. | Describe the final test period as a fixed chronological evaluation partition with prior exploratory exposure, rather than an entirely untouched holdout. | Freeze subsequent model configurations before final test evaluation and disclose prior exposure in the manuscript. |

#### Final comparison with frozen models

The final comparison used 1,333,191 common November–December 2025 forecast pairs covering 27,476
catalog objects. Orbital-only XGBoost (M0) had the lowest pair-weighted MAE and reduced MAE by
57.09% relative to persistence. The reduction was 52.07% when each catalog object received equal
weight.

Adding K-means features to the raw-weather model reduced pair-weighted MAE by 1.10% (M4 vs. M1).
Adding fuzzy C-means memberships reduced it by 0.60% (M5 vs. M1). Both gains survived omitting any
single test block and were smaller under equal-object weighting, at 0.59% and 0.21%, respectively.
M4 and M5 still had 3.07% and 3.58% higher pair-weighted MAE than M0.

These are descriptive results for a fixed retrospective test period with prior exploratory exposure.
The weekly and object-weighted checks describe stability within that period. Operational
availability and performance across other periods remain open questions.

[Reproducible final
comparison](https://github.com/adrienabbey/SatelliteML/blob/276b2309e92315b72257e9a7dbb550c311d5d87b/Notebooks/05_xgboost_clustering_comparison.ipynb)

### 7.4 Supplementary analyses under consideration

These are candidates, not required additions to the current baseline.

| Analysis | Purpose | Priority |
| --- | --- | --- |
| Independent nearest-target verification | Establish correctness of matching decisions | High |
| Canonical representative-selection tests | Verify deterministic source selection | High |
| Source anomaly and quality-status analysis | Distinguish source inconsistencies from genuine changes | High |
| Per-object error summaries | Detect performance variation masked by pair-weighted metrics | Medium |
| Dependence-aware statistical inference | Quantify uncertainty without assuming independent pairs | Medium |
| Forecast-horizon error breakdown | Determine whether prediction quality depends on actual matching interval | Medium |
| Quality-filtered sensitivity experiment | Assess justified eligibility policies using separately versioned data | Conditional |
| Alternative forecast horizons and historical weather windows | Investigate temporal response and feature alignment | Future work |

### 7.5 Reporting principles

For the final paper:

- Separate verified observations from possible explanations.
- Report original unfiltered results before sensitivity analyses.
- Distinguish source-record validation from physical orbital correctness.
- State the population over which forecasting metrics were computed.
- Record dataset versions, pairing policies, feature definitions, chronological partitions, and
  model-selection procedures.
- Avoid describing retrospective epoch-aligned results as proof of real-time forecasting
  performance.
- Distinguish statistically significant improvements from practically meaningful ones.

Not every limitation requires a new experiment. Some should be addressed in the Methods or
Limitations sections, while others justify targeted supplementary analysis.

### 7.6 Decision history

| Date | Decision | Rationale |
| --- | --- | --- |
| 2026-11-24 | Preserve canonical TLE v1 and forecast-pair v1 for the current baseline. | No confirmed defect yet justifies changing published experiment inputs. |
| 2026-11-24 | Keep extreme observations in official M0 evaluation. | Post-hoc exclusion based on test behavior would weaken evaluation validity. |
| 2026-11-24 | Prioritize pairing verification and source-quality investigation before extensive tuning. | Data validity is more consequential than optimization at the current stage. |
| 2026-11-24 | Adopt the completed-interval environmental alignment policy. | Hourly source-row timestamps do not adequately represent the completion times of all environmental measurements. |
| 2026-11-24 | Preserve historical M1 v1 but exclude it from final model selection. | Identified nominal environmental measurement-time look-ahead makes it unsuitable as a reference forecasting configuration. |
| 2026-11-24 | Preserve the complete original forecasting population across subsequent model variants. | Missing environmental observations should not introduce incomparable evaluation populations. |
| 2026-11-24 | Use unique cadence-aware environmental states for clustering. | This maintains consistency with the raw-weather forecasting representation and avoids satellite-dependent replication. |
| 2026-11-24 | Publish the corrected environmental-state dataset to shared read-only storage. | Both contributors require the same verified environmental input. Access and dataset fingerprints were verified from both environments. |
| 2026-11-24 | Preserve Notebook 03 as the completed raw-weather comparison. | Subsequent clustering and forecasting integration should remain separate reproducible experiments. |
