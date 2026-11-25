# Environmental Clustering: Forecasting Integration Review

**Project:** SatelliteML  
**Date:** November 24, 2026  
**Scope:** Preparing K-Means and Fuzzy C-Means for integration with XGBoost forecasting

## 1. Purpose

The next phase of our project involves integrating the environmental clustering results with the
XGBoost forecasting pipeline.

The existing clustering notebook provides a foundation for this work. However, the forecasting
experiments introduce additional methodological requirements that differ from those of exploratory
environmental analysis.

This document identifies the changes needed to support a controlled, reproducible comparison between
orbital-only, raw-weather, and cluster-enhanced forecasting models.

Where practical, we should retain the existing clustering algorithms, evaluation metrics, and
visualization methods.

I recommend preserving `UnsupervisedClusteringWeather.ipynb` as the original exploratory experiment
and implementing these changes in a separate notebook, such as `weather_clustering_v2.ipynb`.

## 2. Summary of Requested Changes

| Priority | Area | Requested change |
| --- | --- | --- |
| Required | Environmental dataset | Adopt the corrected cadence-aware environmental states. |
| Required | Temporal separation | Fit preprocessing and clustering exclusively on training observations. |
| Required | Feature selection | Explicitly select the eight agreed environmental predictors. |
| Required | Preprocessing | Use consistent preprocessing for both algorithms and all candidate evaluations. |
| Required | Cluster selection | Reevaluate cluster counts without using the test partition. |
| Required | Held-out observations | Generate assignments and memberships using frozen training-fitted models. |
| Required | Export | Adopt the revised environmental-state identifiers and output schema. |
| Required | Reproducibility | Record preprocessing, fitted model parameters, and dataset provenance. |
| Recommended | Missing values | Use training-fitted median imputation for partially missing states. |
| Recommended | Diagnostics | Adjust visualizations to respect chronological partitions and missing observations. |

The required changes primarily concern experimental validity and compatibility with the forecasting
pipeline. The recommended changes concern coverage, interpretation, and reproducibility.

## 3. Adopt the Revised Environmental Dataset

### Current implementation

The existing notebook uses:

```text
/lab/datasets/environmental/omni2_2025_v1/observations.parquet
```

This remains our authoritative source of historical environmental measurements.

However, the forecasting workstream identified a temporal alignment issue associated with the
different measurement cadences represented in OMNI2.

Although OMNI2 records are organized hourly:

- Five of our selected features represent hourly measurements.
- Kp and ap represent three-hour geomagnetic measurement intervals.
- F10.7 represents a daily solar radio flux measurement.

Selecting the preceding hourly record does not necessarily ensure that all represented measurements
have been completed by the forecasting origin.

### Why this matters

Our timing audit identified nominal future measurement information in approximately:

- 91.25% of training forecast pairs.
- 90.68% of validation forecast pairs.

A revised environmental-state dataset has been constructed and independently validated to address
this issue.

The corrected representation preserves all 6,843,349 orbital forecasting pairs while eliminating the
identified nominal measurement-time violations.

### Requested change

Use `weather_states_2025_v2` as the environmental input for the forecasting-compatible clustering
experiments.

The dataset is available at:

```text
/lab/datasets/environmental/weather_states_2025_v2/
├── observations.parquet
└── manifest.json
```

**Availability:** Published and verified on November 24, 2026.

Both contributors' JupyterLab environments have successfully:

- Read the Parquet file and manifest.
- Verified the exact Parquet SHA-256 fingerprint.
- Loaded all 8,760 environmental states.
- Confirmed unique environmental-state identifiers.
- Confirmed the expected chronological partition counts.

The shared dataset directory is mounted read-only in both environments. Write access to Dominic's
personal results, models, and workspace directories has also been verified.

No additional permissions, dataset transfers, or environmental preprocessing are required to begin
the revised clustering experiments.

### Revised alignment policy

The revised dataset applies the `completed_intervals_v2` alignment policy.

Each environmental state corresponds to a UTC hour boundary and represents measurements whose
nominal measurement intervals have been completed by that boundary.

| Environmental features | Measurement selection |
| --- | --- |
| IMF magnitude, GSM Bz, proton density, solar-wind speed, Dst | Latest completed hourly interval |
| Kp and ap | Latest completed three-hour interval |
| F10.7 | Previous UTC calendar day's measurement |

The dataset retains all 8,760 hourly environmental states, including states containing missing
measurements.

Each environmental state has a unique `weather_state_id`, which replaces the original
`weather_row_id` as the primary clustering integration key.

Source-row identifiers and measurement interval information remain available for provenance.

### Verify dataset access

The following code can be used at the beginning of the revised clustering notebook:

```python
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

dataset = Path(
    "/lab/datasets/environmental/weather_states_2025_v2"
)

parquet = dataset / "observations.parquet"

manifest = json.loads(
    (dataset / "manifest.json").read_text()
)

expected_sha256 = (
    "897453ac75f2cc7aa8f96bbb46418a951"
    "477019d6d8bdc47fcfa0f9e841b22ae"
)

actual_sha256 = hashlib.sha256(
    parquet.read_bytes()
).hexdigest()

assert actual_sha256 == expected_sha256
assert actual_sha256 == manifest["parquet_sha256"]

assert (
    manifest["alignment_policy"]
    == "completed_intervals_v2"
)

states = pq.ParquetFile(parquet).read(
    use_threads=False
).to_pandas(
    use_threads=False
)

assert len(states) == 8760
assert states["weather_state_id"].is_unique
assert states["state_time_utc"].is_unique

assert states.groupby("split").size().to_dict() == {
    "train": 5832,
    "validation": 1464,
    "test": 1464,
}

print("Environmental dataset verified.")

display(states.groupby("split").size())
```

There is no need to independently reconstruct the environmental alignment. Both workstreams will
consume the same validated dataset.

The revised alignment addresses identifiable nominal measurement-time look-ahead. Historical
operational publication times remain unknown, so the resulting forecasting experiments remain
retrospective and epoch-aligned.

## 4. Enforce Chronological Separation

### Current implementation

The existing K-Means and FCM experiments fit their preprocessing transformations and clustering
models using the available observations from the full 2025 dataset.

This is appropriate for exploratory analysis intended to characterize environmental conditions
throughout the year.

However, the forecasting experiments require a different approach.

### Why this matters

Even though clustering is unsupervised, fitting a scaler or clustering model on future observations
allows information from the evaluation periods to influence the resulting feature representation.

For example, environmental conditions occurring in December could influence cluster centers
subsequently used to represent observations from January.

This would introduce information into the forecasting pipeline that would not have been available
during model development.

### Requested change

Use the chronological partitions already established by the forecasting workstream:

| Partition | Period (UTC) | Environmental states |
| --- | --- | ---: |
| Training | January–August 2025 | 5,832 |
| Validation | September–October 2025 | 1,464 |
| Test | November–December 2025 | 1,464 |

These partitions are already provided in the revised environmental dataset through its `split`
column.

All preprocessing transformations and cluster centers must be fitted using training observations
only.

Validation observations may be used to evaluate candidate clustering configurations and support
model selection, but must not contribute to fitted preprocessing parameters or cluster centers.

Test observations must not be used to select:

- Environmental features.
- Missing-value handling.
- Scaling methods.
- Cluster counts.
- Initialization seeds.
- Clustering hyperparameters.

Once the configurations have been selected, the fitted preprocessing transformations and cluster
centers should remain fixed when generating validation and test features.

The original full-year clustering results should be retained as exploratory findings rather than
treated as independent evidence of held-out performance.

## 5. Explicitly Select Environmental Features

### Current implementation

Some sections of the notebook select predictors automatically using numeric data types and
exclusions.

The final combined clustering export already improves upon this approach by explicitly selecting the
eight intended environmental predictors.

### Why this matters

Automatic numeric feature selection can inadvertently include identifiers, missing-value counts, or
other metadata that are not intended to represent physical environmental conditions.

For example, the original FCM candidate evaluation may include the numeric `missing_feature_count`
field. Although that field should become constant after incomplete observations are removed, it is
not an intended environmental predictor.

The revised dataset also introduces additional provenance fields that should not participate in
clustering.

### Requested change

Use the same explicitly defined feature list throughout preprocessing, candidate evaluation, final
fitting, and prediction:

```python
WEATHER_FEATURES = [
    "bt_nt",
    "bz_gsm_nt",
    "proton_density_cm3",
    "solar_wind_speed_kms",
    "kp",
    "dst_nt",
    "ap",
    "f107_sfu",
]
```

Maintain this feature ordering in the fitted preprocessing pipeline and clustering artifacts.

Identifiers, timestamps, partition labels, and missing-feature counts should remain available as
metadata, but must not be used as clustering predictors.

Kp and ap are closely related geomagnetic indices and may introduce some redundancy into the
distance-based representation. For consistency with the raw-weather forecasting experiment, I
recommend retaining both in the primary analysis. Their influence could be investigated separately
if time permits.

## 6. Establish Consistent Preprocessing

### Current implementation

The existing notebook uses different preprocessing methods during different stages of clustering:

| Experiment | Scaling method |
| --- | --- |
| K-Means candidate evaluation | RobustScaler |
| FCM candidate evaluation | StandardScaler |
| Final combined clustering export | RobustScaler |

There are also differences in initialization settings between candidate evaluation and final
fitting.

### Why this matters

Both K-Means and FCM depend on distances between observations and cluster centers.

Changing the scaling method changes the geometry of the feature space, which may affect:

- Relative feature importance within distance calculations.
- Cluster centers.
- Cluster assignments and fuzzy memberships.
- Clustering-quality metrics.
- The cluster count favored by those metrics.

Consequently, the candidate evaluation should use the same preprocessing that will be used to
generate the final clustering features.

### Requested change

Use a common preprocessing pipeline for both K-Means and FCM.

The pipeline should be fitted exclusively on eligible training observations and subsequently applied
without refitting to validation and test observations.

Since the final combined export already uses `RobustScaler`, I recommend retaining that scaler as
the initial configuration.

Space-weather measurements can contain substantial extremes, making robust estimation of feature
location and scale a reasonable starting point. This does not mean that the clustering algorithms
themselves become robust to extreme observations.

The same fitted preprocessing pipeline should be used throughout:

1. K-Means candidate evaluation.
2. FCM candidate evaluation.
3. Selected model fitting.
4. Validation prediction.
5. Test prediction.
6. Forecasting feature export.

## 7. Revise Missing-Value Handling

### Current implementation

The existing clustering notebook removes observations containing missing environmental measurements
before fitting its models.

The final export subsequently joins the resulting assignments back to the original dataset, which
preserves the original observation population.

### Why this matters

The corrected environmental dataset contains a small number of incomplete states, including missing
measurements caused by the absence of prior-year history.

| Partition | Complete | Partially missing | Entirely missing |
| --- | ---: | ---: | ---: |
| Training | 5,755 | 76 | 1 |
| Validation | 1,451 | 13 | 0 |
| Test | 1,457 | 7 | 0 |

Removing incomplete observations from clustering is a defensible approach, but it reduces the number
of states that receive cluster-derived forecasting features.

Since the overall missingness is low, we can preserve more of the environmental population with a
relatively simple imputation strategy.

### Recommended change

Use training-fitted median imputation for partially missing environmental states.

An entirely missing environmental state should remain unassigned rather than being represented as an
artificial observation consisting entirely of imputed medians.

This results in 5,831 eligible training states.

A possible preprocessing implementation is:

```python
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import RobustScaler

features = states[WEATHER_FEATURES]

eligible = features.notna().any(axis=1)

train_mask = (
    states["split"].eq("train")
    & eligible
)

preprocessor = Pipeline([
    (
        "imputer",
        SimpleImputer(strategy="median"),
    ),
    (
        "scaler",
        RobustScaler(),
    ),
])

X_train = preprocessor.fit_transform(
    features.loc[train_mask]
)

assert len(X_train) == 5831
```

Validation and test states should use `preprocessor.transform()`, not `fit_transform()`.

The original environmental values must remain unchanged. Imputation should apply only to the feature
matrices used by the clustering algorithms.

If complete-case clustering is preferred, we can discuss that alternative, provided the missing
assignments are preserved and the supervised forecasting population remains unchanged.

## 8. Reevaluate Cluster Counts and Configuration Parameters

### Current implementation

The existing exploratory experiments evaluate candidate cluster counts from 2 through 15.

The selected configurations in the combined export are:

- K-Means: four clusters.
- FCM: three clusters.

These remain useful candidate configurations.

However, the candidate evaluations and final export differ in some settings:

| Parameter | Candidate evaluation | Final export |
| --- | ---: | ---: |
| K-Means `n_init` | 20 | 10 |
| K-Means random seed | 98 | 98 |
| FCM random seed | 923 | 822 |
| FCM scaling | StandardScaler | RobustScaler |

### Why this matters

The revised environmental dataset differs from the original observations, and restricting clustering
to training data changes the fitting population.

Additionally, changing preprocessing or initialization between candidate evaluation and final
fitting can weaken the justification for the selected configurations.

### Requested change

Repeat the cluster-count evaluations using the corrected environmental dataset and consistent
training-fitted preprocessing.

The existing evaluation functions can largely be reused.

I suggest the following starting parameters:

| Parameter | K-Means | FCM |
| --- | --- | --- |
| Candidate cluster counts | 2–15 | 2–15 |
| Initialization | k-means++ | Existing FCM initialization |
| Random seed | 98 | 923 |
| Number of initializations | 20 | Document selected approach |
| Maximum iterations | 500 | 600 |
| Fuzziness parameter | — | 2.0 |
| Convergence tolerance | Document sklearn setting | 0.005 |

These settings are based on the existing candidate-evaluation experiments rather than an assumption
that they are optimal.

Other settings are acceptable if their selection is documented and they are evaluated consistently.

Retain the existing clustering-quality metrics:

**K-Means:**

- Inertia.
- Silhouette score.
- Davies–Bouldin index.
- Calinski–Harabasz index.

**Fuzzy C-Means:**

- Fuzzy partition coefficient.
- Modified partition coefficient.
- Partition entropy.
- Xie–Beni index.

Where appropriate, evaluate the selected training-fitted configurations on validation observations.

The final cluster counts should be justified using clustering-quality metrics, cluster
distributions, initialization stability, convergence behavior, and interpretability.

There is no requirement that K-Means and FCM use the same number of clusters.

The selected configurations should be established before evaluating their downstream XGBoost
forecasting performance. This will help us distinguish the usefulness of environmental clustering
from additional supervised hyperparameter optimization.

## 9. Generate Held-Out Cluster Features Without Refitting

### Current implementation

The existing combined export generates clustering assignments for the complete eligible
environmental dataset using models fitted on those observations.

### Why this matters

For the forecasting experiments, validation and test environmental states must be represented using
the models learned from the training period.

Generating new assignments is appropriate. Re-estimating the cluster centers using held-out
observations is not.

### Requested change

Fit K-Means and FCM exclusively on the preprocessed training states.

For K-Means, use the fitted model's `predict()` method to assign subsequent environmental states:

```python
kmeans_model.fit(X_train)

validation_labels = kmeans_model.predict(
    X_validation
)
```

For FCM, retain the training-fitted centers and use `cmeans_predict()` to calculate memberships for
subsequent states:

```python
import skfuzzy as fuzz

validation_memberships, *_ = (
    fuzz.cluster.cmeans_predict(
        X_validation.T,
        fcm_centers,
        m=FUZZINESS,
        error=FCM_ERROR,
        maxiter=MAX_ITER,
        seed=FCM_RANDOM_STATE,
    )
)
```

The same approach should be used for test observations after the model configuration has been
finalized.

Verify that:

- Cluster assignments correspond to valid cluster identifiers.
- FCM memberships contain finite values between zero and one.
- Membership coefficients sum to approximately one for every eligible state.
- Entirely missing environmental states retain missing assignments and memberships.
- FCM convergence behavior is documented.
- The preprocessing parameters and cluster centers are not modified during held-out prediction.

Cluster identifiers are arbitrary and should not be interpreted as ordered numerical quantities.

The forecasting workstream will handle categorical encoding of K-Means assignments and use the full
FCM membership vectors as predictors.

## 10. Update the Clustering Export Interface

### Current implementation

The current notebook exports a combined dataset to:

```text
/lab/results/space_weather_clustered.parquet
```

It includes K-Means assignments, dominant FCM assignments, membership coefficients, and maximum
membership.

### Why this matters

The revised environmental states are assembled from measurements originating from multiple OMNI2
source rows.

Consequently, the original `weather_row_id` is no longer an appropriate primary join key.

The forecasting dataset now references a derived `weather_state_id`, which identifies the complete
cadence-aware environmental representation associated with a forecasting origin.

### Requested change

Publish a separate, versioned clustering feature dataset.

Proposed location:

```text
/lab/results/weather-clustering/completed_intervals_v2/
├── weather_clusters.parquet
└── manifest.json
```

The following output schema is proposed:

| Field | Description |
| --- | --- |
| `weather_state_id` | Unique environmental-state identifier |
| `state_time_utc` | UTC environmental-state timestamp |
| `split` | Training, validation, or test partition |
| `environment_dataset_version` | `weather_states_2025_v2` |
| `clustering_run_id` | Identifier for the clustering experiment |
| `kmeans_cluster` | Nullable integer hard-cluster assignment |
| `fcm_membership_0` | Membership in FCM cluster 0 |
| `fcm_membership_1` | Membership in FCM cluster 1 |
| `fcm_membership_2` | Membership in FCM cluster 2, if applicable |
| Additional membership columns | One for every remaining FCM cluster |
| `fcm_cluster` | Optional dominant cluster identifier |
| `fcm_max_membership` | Optional maximum membership coefficient |

The number of FCM membership columns must correspond to the selected number of clusters.

The export should:

- Contain exactly 8,760 environmental-state rows.
- Preserve every original `weather_state_id`.
- Contain no duplicate state identifiers.
- Preserve the original timestamps and chronological partitions.
- Retain missing cluster features for entirely missing states.
- Preserve the complete FCM membership vector.
- Remain separate from the authoritative environmental dataset.

The forecasting workstream will join these features to the existing orbital forecast pairs using
`weather_state_id`.

No additional orbital data processing is required within the clustering notebook.

## 11. Record Reproducibility Information

### Current implementation

The existing notebook exports clustering results, but does not yet publish a corresponding
experiment manifest or persist the fitted preprocessing and clustering artifacts.

### Why this matters

Once the clustering features become predictors in a supervised forecasting experiment, we need to
establish precisely which dataset, transformations, and fitted clustering models generated them.

This also allows us to reproduce the assignments without repeating cluster selection or fitting new
models.

### Requested change

Save the fitted preprocessing and clustering artifacts alongside a documented experiment
configuration.

A proposed artifact organization is:

```text
/lab/models/weather-clustering/completed_intervals_v2/
├── preprocessor.joblib
├── kmeans.joblib
└── fcm_centers.npy
```

For example:

```python
import joblib
import numpy as np

joblib.dump(
    preprocessor,
    model_dir / "preprocessor.joblib",
)

joblib.dump(
    kmeans_model,
    model_dir / "kmeans.joblib",
)

np.save(
    model_dir / "fcm_centers.npy",
    fcm_centers,
)
```

The manifest should record:

- Environmental dataset version and SHA-256 fingerprint.
- Environmental alignment policy.
- Clustering run identifier.
- Chronological partition definitions.
- Training observation counts.
- Selected environmental features and their ordering.
- Missing-value handling policy.
- Fitted imputation and scaling parameters, or references to their saved artifacts.
- Candidate and selected cluster counts.
- Clustering hyperparameters.
- Random seeds and initialization settings.
- Convergence information.
- Clustering evaluation metrics.
- Relevant Python library versions.
- Output dataset and model artifact fingerprints.

Existing experiment outputs should not be silently overwritten when configurations change. A new run
identifier or dataset version can distinguish subsequent experiments.

### Artifact handoff

The contributors have separate writable results and model directories. However, Dominic's host
directories are nested within the directories mounted into Adrien's forecasting environment.

Consequently, the expected artifact locations are:

| Artifact | Dominic's container | Adrien's container |
| --- | --- | --- |
| Clustering dataset | `/lab/results/weather-clustering/completed_intervals_v2/` | `/lab/results/dominic/weather-clustering/completed_intervals_v2/` |
| Fitted models | `/lab/models/weather-clustering/completed_intervals_v2/` | `/lab/models/dominic/weather-clustering/completed_intervals_v2/` |

The current Docker mount configuration supports this directory arrangement.

Once the clustering experiment is complete:

1. Save the clustering Parquet file and manifest in the versioned results directory.
2. Save the fitted preprocessing and model artifacts in the versioned models directory.
3. Commit and push the notebook and relevant source code to GitHub.
4. Notify Adrien of the completed run identifier and artifact locations.
5. Verify that the forecasting environment can read the exported artifacts.

A separate manual file transfer should not be necessary if the generated files have suitable
ownership and permissions.

Do not commit generated datasets or serialized model artifacts to GitHub.

The forecasting workstream will consume and validate the clustering outputs without modifying them.

## 12. Refine Diagnostic Visualizations

The existing visualization methods can largely be retained. However, some adjustments would make
them more consistent with the revised experimental methodology.

These refinements are recommended rather than prerequisites for initial forecasting integration.

### 12.1 Visual Assessment of Tendency (VAT)

Use the agreed environmental feature list and training-fitted preprocessing.

If VAT is used to inform cluster-count selection, its input observations must exclude the test
partition.

This will make the VAT distance representation more directly comparable to the space in which the
clustering algorithms operate.

### 12.2 Cluster Feature Heatmaps

The current implementation standardizes cluster means using global environmental feature statistics.

For comparisons between training and validation periods, consider using training-period reference
statistics.

This provides a consistent reference frame and avoids independently redefining what constitutes a
relatively high or low environmental measurement in each period.

### 12.3 PCA Visualizations

If PCA is used to compare cluster structure across chronological partitions, fit the PCA
transformation on training observations and apply the same transformation to validation
observations.

PCA should remain a visualization technique unless we explicitly decide to evaluate dimensionality
reduction as part of the clustering pipeline.

### 12.4 Cluster Transition Matrices

The existing transition analysis removes missing assignments before comparing successive
observations.

This can unintentionally treat observations separated by several hours as consecutive hourly
transitions.

I recommend retaining timestamps and counting transitions only when:

- Both observations have valid cluster assignments.
- Their timestamps differ by exactly one hour.
- Any relevant partition boundary restrictions are satisfied.

This will make the transition probabilities easier to interpret.

### 12.5 FCM Membership Confidence

The existing maximum-membership calculation is useful for characterizing the degree of membership
concentration.

However, maximum membership should not necessarily be interpreted as a calibrated probability or
statistical confidence measure.

I recommend referring to this quantity as **maximum membership** in exported data, figures, and the
final report.

### 12.6 Temporal Cluster Distributions

When plotting weekly or monthly cluster distributions, report the number of valid assignments and
the number of missing assignments within each interval.

This will help distinguish actual changes in cluster prevalence from differences in observation
coverage.

For FCM, an optional complementary visualization would show average membership coefficients over
time rather than relying exclusively on dominant-cluster assignments.

## 13. Integration Acceptance Criteria

### Infrastructure readiness

The following prerequisites were verified on November 24, 2026:

- [x] Corrected environmental dataset published to shared storage.
- [x] Dataset mounted read-only in both contributors' environments.
- [x] Dataset fingerprint verified from both environments.
- [x] Expected environmental-state counts and partition sizes verified.
- [x] Dominic's results, models, and workspace directories are writable.

### Revised clustering experiment

Before the revised clustering output is incorporated into the forecasting pipeline, we should verify
the following:

- [ ] The clustering notebook verifies the environmental dataset fingerprint.
- [ ] All eight agreed environmental features are explicitly selected.
- [ ] Preprocessing is fitted exclusively on eligible training states.
- [ ] K-Means is fitted exclusively on training states.
- [ ] FCM is fitted exclusively on training states.
- [ ] Candidate evaluations use consistent preprocessing and configuration settings.
- [ ] Selected cluster counts are documented and justified.
- [ ] Clustering convergence and initialization settings are documented.
- [ ] No additional test-period information is used for model selection.
- [ ] Validation and test features are generated using frozen training-fitted models.
- [ ] The clustering export contains exactly 8,760 unique environmental-state identifiers.
- [ ] Chronological partitions and timestamps are preserved.
- [ ] Eligible K-Means assignments correspond to valid cluster identifiers.
- [ ] Eligible FCM membership coefficients are finite and between zero and one.
- [ ] All eligible FCM membership vectors sum to approximately one.
- [ ] Missing cluster features are represented explicitly.
- [ ] Fitted preprocessing and clustering artifacts are retained.
- [ ] The experiment manifest documents the dataset, configuration, and output provenance.
- [ ] The completed clustering export is readable from the forecasting environment.
- [ ] The revised notebook and source code are committed to GitHub.

The original full-year clustering pilot remains exploratory evidence. Its prior exposure to the
test-period environmental distribution will be acknowledged in the final report.

## 14. Proposed Implementation Order

To minimize duplicated work and keep the remaining project schedule manageable, I suggest the
following sequence:

1. Load the shared environmental-state dataset and verify its fingerprint within the revised
   notebook.
2. Create the revised clustering notebook while preserving the original exploratory notebook.
3. Establish the common training-only preprocessing pipeline.
4. Repeat the existing K-Means and FCM candidate evaluations.
5. Select and document the clustering configurations.
6. Generate assignments and memberships using the fitted models.
7. Validate and publish the versioned clustering feature dataset.
8. Coordinate integration with the forecasting workstream.
9. Refine the existing visualizations for the final report as time permits.

The immediate priority is producing a scientifically defensible and reproducible environmental
representation for the forecasting experiments.

The intention is not to substantially expand the clustering workstream or replace the existing
analysis. Most of the required changes concern the input dataset, fitting boundaries, preprocessing
consistency, and output interface.

The existing clustering and evaluation methods should remain useful throughout this process.
