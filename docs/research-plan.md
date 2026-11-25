# SatelliteML — Research Plan

**Status:** Draft — revised for team review  
**Last updated:** November 24, 2026  
**Project:** Evaluating the Impact of Space Weather and Unsupervised Clustering on Satellite Mean
Motion Prediction Using XGBoost

## 1. Research Objective

Our central research question is:

**Do space-weather observations improve the prediction of future satellite mean motion, and can
unsupervised clustering of environmental conditions provide additional predictive value beyond the
raw weather measurements?**

We will investigate this using historical orbital elements, space-weather observations, unsupervised
clustering, and supervised regression.

The goal is to evaluate these relationships empirically, not to assume that adding weather or
cluster features must improve prediction performance.

Our professor has approved using a single modality for clustering if necessary and has offered to
review preliminary results. We therefore propose clustering **space-weather observations
independently**, rather than requiring orbital and environmental measurements to be clustered
together.

This plan follows the direction established in our current manuscript draft, with additional
implementation and validation considerations.

## 2. Available Datasets

We have two independently deployed MariaDB databases on the Framework Desktop.

### Dataset A: Legacy Fused Archive

Approximately 400 GB of logical database content, including about 116 million fused satellite
observations collected between April and September 2026.

**Advantages:** Large dataset, extended collection period, orbital and environmental fields already
combined.

**Limitations:** The original fusion code contained an orbital-source selection bug, sometimes
choosing stale CelesTrak elements over fresher Space-Track elements. The archive also includes
substantial repetition of the same orbital solutions and collection gaps.

**Proposed use:** Exploratory analysis, comparison experiments, and carefully filtered baseline
data. We will not assume that all fused observations are valid or independent.

### Dataset B: Refactored Historical Collector

A separate, newer MariaDB database populated by the refactored WrightStateSatResearch pipeline.

Repository: <https://github.com/adrienabbey/WrightStateSatResearch>

The implementation supports versioned Space-Track orbital elements, SATCAT history, NOAA SWPC
observations, and selected historical imports, including GP history, TLE archives, and NASA OMNI2
weather records.

**Advantages:** Improved provenance, timestamp tracking, historical preservation, deduplication, and
operational safeguards.

**Limitations:** Recent live collection has a shorter observation window. Historical backfills and
their actual coverage must be verified.

**Proposed use:** Primary source for reproducible orbital/weather datasets and forecasting
experiments, subject to validation.

We will preserve the provenance of both datasets rather than treating them as interchangeable.

Historical imports into the newer database may expand the useful training period, while newly
collected observations may provide a later evaluation period. These roles will depend on verified
coverage and data quality.

## 3. Main Experimental Methodology

### Established experimental configuration — November 24, 2026

The primary experiments use historical orbital and environmental observations from calendar year
2025.

The supervised prediction target is the change in TLE-derived mean motion over an approximately
24-hour horizon, with a target-matching tolerance of plus or minus one hour.

The chronological evaluation partitions are:

| Partition | Dates (UTC) |
| --- | --- |
| Training | January–August 2025 |
| Validation | September–October 2025 |
| Test | November–December 2025 |

The reference orbital forecasting population contains 6,843,349 pairs.

The environmental representation uses completed nominal measurement intervals rather than uniform
preceding-hour source-row selection.

The reference environmental dataset is `weather_states_2025_v2`, and the corresponding integrated
forecasting dataset is `forecast_weather_2025_v2`.

All subsequent M1–M5 configurations use this common environmental representation.

Environmental clustering operates on unique hourly states, independently of satellite replication.

Historical raw-weather and full-year clustering experiments are retained as exploratory
methodological comparisons.

The original six-model XGBoost ablation design remains unchanged.

### 3.1 Orbital Forecasting

Our primary prediction target will be the mean motion reported in a later, distinct GP orbital
solution for the same satellite.

We will construct input/target pairs using a specified forecast horizon and matching tolerance. Both
will be selected after analyzing the actual distribution of GP update intervals.

The input features may include:

- Current and preceding mean motion.
- Eccentricity, inclination, and B*.
- Historical changes and timing between available GP solutions.
- Time-aligned environmental measurements.
- Optional environmental cluster assignments or membership values.

We will also investigate predicting **change in mean motion** as a secondary formulation, since
absolute mean motion may be dominated by the last known value.

The prediction target is a **future published orbital estimate**, not independently verified
physical orbital truth.

### 3.2 Environmental Clustering

We will apply **K-Means and Fuzzy C-Means (FCM)** to standardized, time-indexed space-weather
observations.

Clustering will use unique environmental observations, not millions of copies of the same weather
measurement repeated across satellites.

**K-Means** will produce a hard cluster assignment for each environmental observation. Each cluster
ID identifies an environmental regime, but its numerical value is arbitrary. Cluster IDs must
therefore be handled as categorical features when supplied to downstream models.

**Fuzzy C-Means** will produce membership coefficients describing how strongly an observation
belongs to each environmental regime. Each coefficient will lie between 0 and 1, and membership
values for an observation should sum to approximately 1.

Both algorithms will be evaluated using appropriate clustering diagnostics, feature distributions,
interpretability, and sensitivity to cluster count and initialization.

Cluster counts and preprocessing choices will be determined using training and validation data only.
Fitted transformations and clustering models will then be applied to validation and test
observations without refitting on those periods.

### 3.3 Clustering Outputs and Feature Representation

The clustering results will be retained as **versioned derived features**, separate from the
authoritative orbital and environmental source records.

For example, a processed environmental observation could have:

| Field | Example |
| --- | ---: |
| `time_utc` | `2026-11-10T12:00:00Z` |
| `kmeans_cluster` | 2 |
| `fcm_membership_0` | 0.08 |
| `fcm_membership_1` | 0.17 |
| `fcm_membership_2` | 0.75 |

*These values are illustrative, not actual experimental results.*

The clustering results are **not ground-truth labels**. They are model-generated representations of
environmental conditions and will be evaluated as additional predictors for XGBoost.

We will store the outputs in separate, versioned Parquet datasets, along with their originating
dataset version, clustering configuration, preprocessing parameters, and fitted model identity.

The environmental features will subsequently be joined with eligible orbital prediction samples
using the defined time-alignment policy.

This approach allows clustering experiments to be repeated without modifying either original MariaDB
database or storing duplicate cluster results across large numbers of satellite records.

### 3.4 XGBoost Ablation Study

We propose retaining the six configurations from the manuscript:

| Model | Orbital features | Raw weather | Cluster features |
| --- | --- | --- | --- |
| M0 | Yes | No | None |
| M1 | Yes | Yes | None |
| M2 | Yes | No | K-Means |
| M3 | Yes | No | Fuzzy C-Means |
| M4 | Yes | Yes | K-Means |
| M5 | Yes | Yes | Fuzzy C-Means |

A persistence baseline will predict that future mean motion remains equal to the last available mean
motion.

All six models will use the same eligible forecast samples, target definition, and chronological
evaluation partitions.

The most important comparisons are:

- **M0 versus M1:** Does raw space-weather information improve predictions?
- **M1 versus M4:** Does K-Means regime information provide additional value beyond raw weather?
- **M1 versus M5:** Do FCM membership values provide additional value beyond raw weather?

Models M2 and M3 additionally investigate whether cluster-derived features provide a useful compact
representation of environmental conditions without the original weather variables.

K-Means cluster IDs will be encoded categorically, such as through one-hot encoding. FCM membership
coefficients will be supplied as continuous numerical features.

Any clustering-derived inputs must come from models fitted exclusively on the corresponding training
period.

### 3.5 Denoising Autoencoder

We propose using a denoising autoencoder as a supplementary experiment to study reconstruction of
environmental patterns or unusual observations.

Reconstruction error may identify unusual patterns, but we will not automatically interpret high
error as evidence of a genuine satellite anomaly.

The autoencoder's exact experimental question will be finalized after examining data coverage and
discussing scope with the team.

This experiment is separate from the primary six-model XGBoost comparison and should not delay the
initial clustering and forecasting work.

## 4. Evaluation and Scientific Validity

The following principles will apply to the experiments:

- **Chronological separation:** Training, validation, and testing will respect observation time.
  Forecast targets must not leak into earlier partitions.
- **Availability-aware inputs:** Predictors must not knowingly contain measurements whose nominal
  measurement intervals extend beyond the forecast origin. Historical operational publication
  availability remains unverified, so the experiments constitute retrospective epoch-aligned
  forecasting rather than demonstrated real-time prediction.
- **Distinct orbital solutions:** Repeated fused snapshots of the same GP solution will not be
  treated as independent forecasting samples.
- **Independent weather observations:** Clustering will operate on environmental records, not
  duplicated satellite-weather combinations.
- **Training-only fitting:** Imputation, scaling, and clustering models must be fitted exclusively
  on training observations. Validation data may inform configuration selection. No additional
  test-period information may be used to select model configurations.
- **Versioned derived features:** Cluster assignments and membership coefficients must be associated
  with the clustering model and dataset version that produced them.
- **Comparable experiments:** All XGBoost configurations will use equivalent samples and evaluation
  rules.
- **Documented provenance:** We will record source datasets, selected timestamps, missingness,
  preprocessing, and known limitations.
- **Prior evaluation-period exposure:** The November–December 2025 period has already been examined
  during orbital-only baseline evaluation and full-year exploratory environmental clustering.
  Subsequent configurations will be frozen before final test evaluation, and this prior exposure
  will be disclosed when reporting generalization results.

Primary forecasting metrics will be MAE and RMSE, with improvements measured against persistence and
orbital-only baselines.

We will also examine performance across environmental regimes, orbital subgroups, and individual
satellites where feasible.

Clustering results will be assessed for meaningful structure and interpretability, rather than
assuming that a mathematically valid partition corresponds to a physically meaningful environmental
regime.

## 5. Proposed Research Workflow

### Stage 1 — Dataset Feasibility and Exploratory Analysis

Audit both databases, measure historical coverage, identify usable orbital sequences, assess weather
coverage, and establish an initial forecast horizon.

Define a shared environmental dataset schema so clustering can begin independently of the orbital
forecasting pipeline.

### Stage 2 — Environmental Clustering Pilot

Prepare environmental observations and run initial K-Means and Fuzzy C-Means experiments.

Evaluate cluster counts, feature distributions, membership behavior, and environmental-regime
interpretation.

Produce initial figures and document the fitted models and preprocessing configuration.

### Stage 3 — Forecasting Baseline

Build valid GP input/target pairs and evaluate persistence and orbital-only XGBoost.

### Stage 4 — Full Model Comparisons

Add raw weather, K-Means cluster features, and Fuzzy C-Means membership values.

Evaluate M0–M5 using consistent splits and document whether clustering adds predictive value beyond
raw weather.

### Stage 5 — Supplementary Experiments and Final Evaluation

Complete the denoising-autoencoder investigation, evaluate the most recent available data, and
finalize reproducible tables and figures.

These stages can overlap. We will not wait for the newer collector to accumulate a particular
database size before starting analysis.

## 6. Proposed Responsibilities

### Adrien — Infrastructure and Forecasting

- Establish shared read-only access to both research databases.
- Implement initial orbital and environmental data extraction.
- Define and validate the shared Parquet dataset formats.
- Construct orbital forecast input/target pairs.
- Implement persistence and XGBoost forecasting baselines.
- Coordinate integration of clustering-derived features.

### Project Partner — Environmental Clustering

- Review the environmental dataset fields and preprocessing requirements.
- Implement K-Means and Fuzzy C-Means.
- Evaluate cluster counts and environmental-regime characteristics.
- Produce and document cluster assignments and FCM membership coefficients.
- Export versioned clustering results for integration into the forecasting experiments.

### Joint Responsibilities

- Approve research scope, dataset contracts, and evaluation rules.
- Select and justify temporal splits and prediction horizons.
- Integrate clustering outputs with forecasting features.
- Review all six main XGBoost configurations.
- Define and complete the autoencoder experiment.
- Validate results, revise the manuscript, and present preliminary findings to the professor.

These responsibilities are intended to support parallel development and can be revised by mutual
agreement.

## 7. Expected Deliverables

We intend to produce:

- A documented, reproducible data-extraction and feature-engineering pipeline.
- Versioned environmental, orbital, clustering, and forecasting datasets.
- K-Means and Fuzzy C-Means implementations and environmental-regime analyses.
- A reproducible cluster-feature export interface.
- A controlled comparison of persistence and six XGBoost configurations.
- A supplementary denoising-autoencoder experiment.
- Figures and tables suitable for the final manuscript.
- A discussion of limitations, particularly source quality, temporal alignment, cluster
  interpretation, and historical versus live observations.

The final report will distinguish actual findings from hypotheses and avoid making causal claims
unsupported by the experiments.

## 8. Decisions for Team Approval

- [ ] Approve the primary research question and mean-motion prediction target.
- [ ] Confirm weather-only clustering as the main unsupervised approach.
- [x] Remove BIRCH from the project scope.
- [x] Assign initial K-Means and Fuzzy C-Means implementation to the project partner.
- [ ] Approve storing clustering outputs as versioned derived features rather than modifying the
  source database's label fields.
- [ ] Approve the six-model XGBoost comparison and persistence baseline.
- [ ] Confirm the denoising autoencoder as a supplementary experiment.
- [ ] Agree to use the newer historical database as the preferred authoritative source, with the
  legacy archive used selectively.
- [ ] Agree on the shared dataset contracts, temporal split policy, and integration process.

**Proposed next step:** Agree on the environmental dataset and clustering-output interfaces,
establish the shared ML infrastructure, and produce initial clustering and forecasting results for
professor feedback.
