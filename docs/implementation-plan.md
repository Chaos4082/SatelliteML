# SatelliteML — Infrastructure and Implementation Plan

**Status:** Working implementation plan  
**Last updated:** November 24, 2026  
**Related document:** [Research Plan](research-plan.md)

## 1. Implementation Objective

Establish a shared, reproducible Python machine-learning environment that can:

1. Read from both existing satellite research databases without modifying their contents.
2. Extract and validate orbital and space-weather data.
3. Produce versioned, ML-ready Parquet datasets.
4. Support independent development of K-Means, Fuzzy C-Means, and forecasting experiments.
5. Store clustering assignments and membership coefficients as reproducible derived features.
6. Reproduce analyses across machines without committing large datasets or database credentials to
   Git.

The immediate priority is to provide functional data interfaces and small validated datasets so both
team members can begin implementing algorithms independently.

The primary experiments are K-Means, Fuzzy C-Means, and XGBoost. A denoising autoencoder remains a
supplementary experiment. BIRCH has been removed from the agreed scope.

## 2. Existing Infrastructure

The Framework Desktop currently hosts two separate Docker Compose stacks.

| Stack | Database | Purpose |
| --- | --- | --- |
| `SatelliteML` | `satellite_ai` | Restored legacy fused dataset |
| `WrightStateSatResearch` | `satellite_ai_v2` | Refactored historical collection |

The legacy database is approximately 400 GB in logical size, although its actual Btrfs physical
storage consumption is substantially lower.

The new collector has independent ingestion services and should continue operating uninterrupted.

**Both databases remain authoritative for their own records. Neither should be migrated, merged, or
modified merely to support ML development.**

## 3. Recommended Database Connectivity

### Design Decision

Add an **analysis service** to the SatelliteML Docker Compose configuration.

This is a Python execution environment, not another database server.

The analysis service should join:

- The existing SatelliteML database network.
- The existing WrightStateSatResearch internal Docker network.

Use Docker's existing internal networking rather than exposing the newer MariaDB service to the LAN
or Internet.

Configure two independently named database connections:

| Connection | Database | Access |
| --- | --- | --- |
| `legacy` | `satellite_ai` | Read-only |
| `historical` | `satellite_ai_v2` | Read-only |

Use unique network aliases or explicit hostnames for the endpoints. Both Compose stacks have a
service called `db`, so relying on that hostname while connected to both networks could resolve
ambiguously.

**Important:** Actual Docker network names, aliases, and container connectivity must be inspected
before writing the final Compose configuration. Do not assume naming conventions are stable.

### Credentials and Permissions

Create dedicated read-only MariaDB accounts in both instances, limited to the respective research
database.

Grant only the privileges required for querying data, such as `SELECT` and `SHOW VIEW`.

Do not reuse ingestion credentials or database root accounts for analysis.

Store connection settings and passwords in an untracked local environment file. Provide an
`.env.example` containing placeholders only.

The existing database containers should remain untouched except for explicitly approved read-only
account configuration or a necessary, reviewed networking adjustment.

### Development Workflow

Prefer one-off commands through the analysis service:

- Dataset extraction.
- Schema validation.
- Data-quality reports.
- Tests.
- Clustering experiments.
- Forecasting experiments.
- Reproducible result generation.

Avoid permanently running a model-training service unless there is an actual need.

An interactive environment can be added later if desired.

### Partner Access

The primary collaboration interface will be **versioned Parquet datasets**, not direct database
credentials.

Both team members may also work through separately authorized development sessions on the Framework
Desktop.

Small representative datasets should be easy to copy to another machine for local experimentation.
Large datasets should remain outside Git and be transferred or accessed through an explicitly agreed
mechanism.

## 4. Proposed Project Structure

Keep the ingestion platform in its existing repository and place all analysis-specific code in
SatelliteML.

```text
SatelliteML/
├── compose.yaml
├── Dockerfile.ml
├── pyproject.toml
├── .env.example
├── .gitignore
├── README.md
├── configs/
│   ├── datasets/
│   └── experiments/
├── src/
│   └── satelliteml/
│       ├── sources/
│       │   ├── connections.py
│       │   ├── legacy.py
│       │   └── historical.py
│       ├── datasets/
│       │   ├── orbital.py
│       │   ├── weather.py
│       │   ├── pairs.py
│       │   ├── validation.py
│       │   └── export.py
│       ├── clustering/
│       │   └── features.py
│       ├── forecasting/
│       └── evaluation/
├── experiments/
│   ├── weather_clustering/
│   │   ├── kmeans/
│   │   └── fuzzy_cmeans/
│   ├── mean_motion_forecasting/
│   └── autoencoder/
├── tests/
│   ├── fixtures/
│   ├── unit/
│   └── integration/
└── docs/
    ├── research-plan.md
    ├── implementation-plan.md
    ├── data-sources.md
    ├── dataset-contracts.md
    ├── methodology.md
    └── development.md
```

The structure is a proposed starting point. New packages and directories should be created as
functionality is implemented, not merely to populate the tree.

Large datasets, model checkpoints, and intermediate outputs will not be committed to Git.

Proposed host storage:

```text
/srv/satelliteml/
├── mariadb/                 # Existing legacy database: preserve
├── datasets/
│   ├── environmental/
│   ├── orbital/
│   ├── clustering/
│   ├── forecasting/
│   └── legacy/
├── results/
├── models/
└── logs/
```

The precise storage layout can be adjusted to match existing directories.

## 5. Python Dependencies

Start with a CPU-compatible Python environment containing:

| Dependency | Purpose |
| --- | --- |
| NumPy, pandas | Numerical processing and analysis |
| DuckDB, PyArrow | Parquet export, efficient querying, columnar data |
| MariaDB connector or SQLAlchemy Core | Read-only database access |
| scikit-learn | K-Means, preprocessing, evaluation, XGBoost-compatible transformations |
| scikit-fuzzy | Fuzzy C-Means and out-of-sample membership calculation |
| XGBoost | Supervised forecasting experiments |
| Matplotlib | Figures and result visualization |
| pytest | Automated tests |
| PyTorch | Denoising autoencoder, added when needed |

Use a standard `pyproject.toml` and reproducible dependency versions.

GPU support is not required for initial clustering or XGBoost experiments. Avoid introducing
ROCm/CUDA-specific dependencies until a demonstrated workload warrants them.

## 6. Dataset Contracts

This is the most important interface between the respective development workstreams.

We should produce **several purpose-specific datasets**, rather than one giant all-purpose fused
table.

### Implemented dataset contracts — November 24, 2026

The original conceptual contracts below describe the broader proposed architecture.

For the current 2025 forecasting experiments, the following implemented contracts take precedence
wherever they differ from the original proposed interfaces.

| Dataset | Location within the applicable JupyterLab environment |
| --- | --- |
| Original OMNI2 | `/lab/datasets/environmental/omni2_2025_v1/` |
| Corrected environmental states | `/lab/datasets/environmental/weather_states_2025_v2/` |
| Original orbital forecasting pairs | `/lab/results/forecasting/forecast_pairs_2025_v1/` |
| Historical weather-aligned forecast pairs | `/lab/results/forecasting/forecast_weather_2025_v1.parquet` |
| Corrected weather-aligned forecast pairs | `/lab/results/forecasting/forecast_weather_2025_v2/` |

The forecasting datasets reside in Adrien's personal results directory.

The original OMNI2 and corrected environmental-state datasets are available from both contributors'
shared read-only dataset mounts.

The current forecasting-compatible clustering contract requires:

- Input dataset: `weather_states_2025_v2`.
- Primary integration key: `weather_state_id`.
- Chronological partition: `split`.
- Environmental-state timestamp: `state_time_utc`.
- Eight explicitly selected environmental predictors.
- Training-only fitted preprocessing and cluster centers.
- Versioned K-Means assignments and full FCM membership vectors.
- Preservation of all 8,760 environmental-state identities.
- Explicit representation of missing cluster features.
- Dataset and model artifact provenance.

The clustering export must join to `forecast_weather_2025_v2` without removing or duplicating any of
its 6,843,349 forecasting pairs.

The original `weather_row_id` contract remains applicable to the historical environmental source and
exploratory pilot, but is superseded by `weather_state_id` for the corrected forecasting
representation.

The detailed clustering integration requirements are maintained in the [Clustering Integration
Review](clustering-integration-review.md).

The complete implemented dataset inventory is maintained in the [2025 Dataset
Guide](2025-datasets-guide.md).

### 6.1 Environmental Observations

Suggested output:

`environmental/environment_hourly.parquet`

**Grain:** One standardized environmental feature vector per defined UTC observation or aggregation
interval.

Representative fields:

| Field | Description |
| --- | --- |
| `weather_row_id` | Stable identifier for the constructed environmental feature row |
| `time_utc` | Canonical observation or aggregation timestamp |
| `source` | Source or documented source combination |
| `available_at_utc` | Earliest supported availability timestamp, if known |
| `kp`, `ap` | Geomagnetic indicators |
| `solar_wind_speed_kms` | Solar-wind speed |
| `proton_density_cm3` | Solar-wind proton density |
| `f107_sfu` | Solar radio flux |
| `xray_flux` | Solar X-ray flux where available |
| `missing_feature_count` | Number of missing requested features |
| `quality_flags` | Source and alignment qualifications |

The exact fields and aggregation cadence must be established from observed source coverage.

Weather variables must retain correct units and missing-value semantics.

Not every source supports every field. In particular, historical OMNI2 and recent SWPC data must not
be assumed to have identical schemas.

If observations from multiple feeds are combined into one row, the construction rules, temporal
alignment, aggregation windows, and source provenance must be documented.

The `weather_row_id` must uniquely and reproducibly identify the resulting environmental observation
within its dataset definition.

**Used by:** K-Means, Fuzzy C-Means, environmental exploratory analysis, and weather-derived feature
construction.

Do not replicate each weather observation for every satellite when fitting clustering models.

This dataset should be implemented early so clustering development can proceed without waiting for
the complete orbital forecasting pipeline.

### 6.2 Orbital Solution History

Suggested output:

`orbital/orbital_solutions.parquet`

**Grain:** One distinct orbital solution per satellite and source-record identity.

Representative fields:

| Field | Description |
| --- | --- |
| `norad_cat_id` | Satellite/object identifier |
| `source` | Source provider and product |
| `source_record_id` | GP ID or other stable identity |
| `orbit_epoch_utc` | Epoch associated with the orbital elements |
| `creation_date_utc` | Provider's GP creation timestamp |
| `first_seen_at_utc` | First observed ingestion timestamp |
| `mean_motion_rev_day` | Mean motion |
| `eccentricity` | Orbital eccentricity |
| `inclination_deg` | Orbital inclination |
| `bstar` | SGP4 drag-related parameter |
| `quality_flags` | Validation and provenance indicators |

Include additional orbital parameters as needed, but avoid adding redundant derived variables
without a research purpose.

**Used by:** Forecast-pair construction, orbital exploratory analysis, and baseline development.

Repeated downloads of an unchanged solution must not become separate samples.

### 6.3 Environmental Clustering Outputs

Suggested output:

`clustering/weather_clusters.parquet`

**Grain:** One set of cluster-derived features per environmental row for a documented experiment and
fitted-model version.

The output must preserve a reliable association with its originating environmental observation.

Representative fields:

| Field | Description |
| --- | --- |
| `weather_row_id` | Identifies the originating environmental feature row |
| `time_utc` | Observation timestamp |
| `environment_dataset_version` | Version of the environmental dataset |
| `clustering_run_id` | Identifies the clustering experiment |
| `kmeans_model_id` | Fitted K-Means model version |
| `fcm_model_id` | Fitted FCM model version |
| `kmeans_cluster` | Hard cluster assignment |
| `fcm_membership_0` | Membership coefficient for cluster 0 |
| `fcm_membership_1` | Membership coefficient for cluster 1 |
| `fcm_membership_2` | Membership coefficient for cluster 2 |
| `split` | Training, validation, or test partition |

The three FCM membership columns above illustrate a three-cluster configuration. The actual number
of columns must match the selected number of clusters.

The schema and manifest must record the number of clusters and their feature-column names.

**K-Means output:**

- Exactly one valid cluster assignment for each eligible environmental row.
- Cluster IDs represented as categorical identifiers, not ordered numerical measurements.
- One-hot encoding or an explicitly supported categorical representation for XGBoost.

**FCM output:**

- One membership coefficient per fitted cluster.
- Finite values between 0 and 1.
- Membership coefficients summing to approximately 1 for each eligible observation.
- Missing or invalid predictions explicitly reported rather than silently repaired.

**Model fitting and prediction:**

- Fit preprocessing and clustering models on training-period weather records only.
- Use those saved transformations and fitted models to generate outputs for validation and test
  periods.
- Do not refit clusters on the complete dataset before creating forecasting features.
- Preserve fitted preprocessing parameters, cluster centers, hyperparameters, random seeds, and
  feature order.
- Record which model generated each output.
- Treat cluster numbering as arbitrary across separately fitted models. Do not assume that cluster 0
  from one experiment identifies the same environmental regime as cluster 0 from another.

Model artifacts should be stored separately from the observation-level output data.

The clustering results are **derived explanatory features, not supervised target labels or
authoritative source annotations**.

They must not be written into the `labels_json` field of the legacy fused database or inserted into
the new collector's original source records.

**Used by:** XGBoost configurations M2–M5, environmental-regime diagnostics, and reproducible
clustering comparisons.

### 6.4 Mean-Motion Forecasting Samples

Suggested output:

`forecasting/forecast_pairs.parquet`

**Grain:** One valid input/target prediction example for one satellite.

Required conceptual fields:

- Satellite ID.
- Input GP solution ID and source.
- Input orbital epoch.
- Input solution availability time.
- Target GP solution ID and source.
- Target orbital epoch and availability time.
- Selected forecast horizon and actual horizon.
- Input orbital features.
- Time-aligned environmental features.
- Environmental feature-row identifier.
- Target mean motion.
- Target change in mean motion.
- Sample quality and provenance fields.
- Chronological split assignment.

The target must come from a later eligible orbital solution. The same underlying solution must not
appear as separate independent samples simply because it was repeatedly fused or downloaded.

Weather features will be selected using an explicit time-alignment policy. Historical observations
unavailable at the forecast origin must be excluded or clearly identified as retrospective.

**Used by:** Persistence baseline and all XGBoost configurations.

### 6.5 Cluster-Enhanced Forecasting Features

The forecasting pipeline will join clustering outputs to the appropriate environmental observations
referenced by the forecast samples.

This join must respect:

- The environmental dataset version.
- The fitted clustering-model identity.
- The feature-row identity and time-alignment policy.
- The chronological split configuration.

Do not join unrelated cluster runs solely because their numerical cluster IDs happen to match.

The resulting features will be selected according to the six-model experiment configuration:

| Model | Added environmental predictors |
| --- | --- |
| M0 | None |
| M1 | Raw weather |
| M2 | K-Means categorical features |
| M3 | FCM membership coefficients |
| M4 | Raw weather and K-Means features |
| M5 | Raw weather and FCM coefficients |

All models must be evaluated using equivalent eligible forecast samples.

Do not drop different sets of samples for different model configurations without explicitly
documenting the resulting loss of comparability.

The clustering feature matrix should be generated deterministically from fitted model artifacts and
dataset manifests. It need not be stored redundantly in the original MariaDB tables.

### 6.6 Legacy Fused Samples

Suggested output:

`legacy/legacy_fused_sample.parquet`

**Grain:** A documented, filtered subset of the old fused archive.

This dataset is optional for the primary experiments.

The extraction process must preserve orbital source, epoch, snapshot time, weather timestamps, and
relevant quality indicators.

Known orbital-source-selection errors must be flagged. A legacy fused snapshot is not considered a
unique GP observation by default.

**Used by:** Exploratory comparison, sensitivity analysis, and investigation of the consequences of
the old fusion bug.

We should not attempt to export the entire 400 GB archive before proving that a bounded sample is
useful.

## 7. Standard Dataset Representation

Use Apache Parquet for large intermediate and final ML datasets.

Advantages include efficient numeric storage, column selection, compression, and direct querying
using DuckDB.

Data conventions:

- UTC timestamps, with timezone interpretation documented.
- Explicit units in schema documentation.
- Numeric types for numerical features.
- True missing values rather than invented zeros.
- Stable identifiers for orbital records and prediction samples.
- Consistent column names across experiments.
- Separate source provenance and quality information.
- Versioned identities for derived clustering features and model artifacts.

Small figures, aggregate results, and summary tables can be exported to CSV or JSON when convenient.

Every published dataset version should include a manifest recording:

- Dataset name and version.
- Extraction timestamp and source database.
- Source tables and selection criteria.
- Source-record coverage and date range.
- Forecast horizon, tolerance, and temporal join policy.
- Filtering and preprocessing rules.
- Code revision used for extraction.
- Row counts, missingness, and validation results.
- Hashes or other appropriate integrity information.

For clustering outputs, the manifest must additionally identify:

- Input environmental dataset version.
- Training/validation/test split definition.
- Feature selection and feature ordering.
- Fitted preprocessing artifacts.
- Algorithm, cluster count, hyperparameters, and random seed.
- Fitted clustering-model version.
- Output column definitions and validation results.

Rebuilding the same dataset version should produce equivalent observations under the documented
rules.

## 8. Data-Quality and Leakage Controls

Before using a dataset for model training, verify:

1. Each orbital input/target pair references distinct eligible GP solutions.
2. Inputs precede targets under the selected availability-time policy.
3. No future weather observations enter historical features.
4. Repeated GP downloads do not inflate effective sample size.
5. Weather observations are clustered independently of satellite replication.
6. Missingness, data gaps, stale orbital elements, and invalid numerical values are reported.
7. Chronological train/validation/test partitions do not share leaked targets.
8. Environmental feature preparation and clustering models are fitted only on training data.
9. Validation/test cluster features use saved training-fitted models, not independently refitted
   clusters.
10. K-Means cluster identifiers are treated categorically by downstream models.
11. FCM memberships have the expected dimensionality, numerical range, and sum-to-one behavior.
12. Each cluster-feature row can be traced back to its environmental dataset and model version.
13. Cluster-derived features do not alter the authoritative databases.
14. Dataset manifests identify the exact source and preparation procedure.

For historical imports, distinguish published GP creation times from locally observed first-seen
times. Do not silently treat archived weather products as if their final values had necessarily been
available operationally at that instant.

## 9. Parallel Development Responsibilities

### Initial Shared Infrastructure

**Suggested owner: Adrien**

- Analysis-container integration with both MariaDB networks.
- Dedicated read-only database connections.
- Shared project configuration and dependencies.
- Common Parquet export and dataset manifests.
- Initial environmental and orbital dataset schemas.
- Foundational unit and integration tests.
- Documentation for running extraction and analysis.

The project partner should review the environmental and clustering-output contracts before they are
finalized.

### Workstream A: Orbital Forecasting

**Suggested primary owner: Adrien**

- Inspect orbital-solution history.
- Define and validate GP prediction-pair construction.
- Analyze practical forecast horizons.
- Implement persistence and orbital-only XGBoost.
- Document target timing and leakage rules.
- Integrate raw weather and clustering-derived features into XGBoost.

### Workstream B: Environmental Clustering

**Suggested primary owner: Project partner**

- Review the environmental dataset contract.
- Identify the core weather features needed for the paper.
- Perform initial environmental exploration.
- Implement K-Means and Fuzzy C-Means.
- Select and justify cluster counts.
- Evaluate clustering quality and environmental-regime characteristics.
- Generate hard cluster assignments and FCM membership coefficients.
- Export reproducible clustering features using the agreed data contract.
- Document preprocessing, fitted models, and clustering results.

### Joint Integration and Evaluation

**Both team members**

- Agree on final dataset filters and temporal splits.
- Agree on the clustering-output format and versioning.
- Integrate weather and cluster features into XGBoost.
- Run and review the six main model configurations.
- Define and evaluate the denoising-autoencoder experiment.
- Cross-check results, figures, and manuscript claims.
- Share preliminary findings with the professor.

Assignments can be redistributed based on availability, interest, or workload.

## 10. Implementation Sequence

### Phase 0 — Confirm Infrastructure and Freeze Initial Interfaces

**Goal:** Make both databases queryable from one development environment and establish a stable
environmental interface.

Tasks:

- Inspect current SatelliteML Compose configuration.
- Identify the actual Docker networks used by both database containers.
- Confirm database names, supported connection methods, and table schemas.
- Approve and create independent read-only accounts.
- Add the analysis service and configuration templates.
- Verify both database connections.
- Add a smoke test that queries each database without writing.
- Agree on the initial environmental dataset fields, cadence, and identifiers.

**Acceptance:** One command launches an analysis environment and successfully reads a small sample
from each database. Both team members have reviewed the initial environmental data contract.

### Phase 1 — Minimal Shared Dataset Pipeline

**Goal:** Enable both team members to start analysis.

Tasks:

- Implement bounded, streaming database queries.
- Build initial orbital and environmental exporters.
- Establish Parquet schemas and dataset manifests.
- Produce small representative datasets.
- Validate types, units, timestamps, and duplicates.
- Publish the initial environmental sample and its schema for clustering work.
- Commit code and configuration templates, not large datasets.

**Acceptance:** Both team members can reproduce the same representative Parquet exports. The project
partner can start K-Means and FCM experiments without requiring the orbital forecasting pipeline to
be complete.

### Phase 2 — Preliminary Experiments in Parallel

**Goal:** Produce meaningful early results.

**Workstream A:**

- GP solution pairing.
- Persistence baseline.
- Orbital-only XGBoost.
- Forecast horizon and target feasibility analysis.

**Workstream B:**

- Weather exploration.
- K-Means implementation.
- Fuzzy C-Means implementation.
- Cluster-count evaluation and regime interpretation.
- Initial clustering-feature export.

**Acceptance:** Reproducible baseline metrics and clustering results are available. At least one
versioned K-Means or FCM feature export can be joined back to its originating environmental dataset.

### Phase 3 — Integrated Research Experiments

**Goal:** Answer the primary research question.

Tasks:

- Fix the forecasting horizon and sample eligibility rules.
- Finalize chronological dataset partitions.
- Fit clustering and preprocessing models using training-period weather only.
- Apply fitted models to validation and test weather observations.
- Add cluster assignments and FCM membership features to forecasting samples.
- Evaluate M0–M5 and persistence.
- Measure performance by environmental regime and relevant satellite categories.
- Record model versions, preprocessing artifacts, and dataset manifests.

**Acceptance:** Comparable forecasting metrics and diagnostic figures are generated for all six
model configurations without temporal leakage or modification of the source databases.

### Phase 4 — Supplementary Analysis and Report Preparation

**Goal:** Complete the wider course scope and produce final evidence.

Tasks:

- Define and evaluate the denoising autoencoder.
- Compare results on older and newer data where feasible.
- Document sensitivity to weather coverage, forecast horizon, cluster count, and source-quality
  filters.
- Freeze dataset versions and experiment configurations.
- Produce final manuscript figures and tables.

**Acceptance:** Reproducible results, limitations, and source documentation support the final
report.

## 11. Testing Strategy

### Unit Tests

Use synthetic records to verify:

- Timestamp selection.
- GP deduplication.
- Forecast-pair construction.
- Missing values.
- Split eligibility.
- Dataset schema validation.
- Stable environmental identifiers.
- K-Means categorical feature encoding.
- FCM membership range and sum-to-one behavior.
- Consistent feature dimensions across training, validation, and testing.
- Rejection of incompatible clustering model and dataset versions.

### Database Integration Tests

Use small fixtures or disposable database instances to verify SQL behavior and read-only query code.

Never run destructive fixtures against the live research databases.

### Clustering Integration Tests

Use synthetic or small representative weather datasets to verify that:

- Fitted transformations use training records only.
- Clustering models can transform or predict features for held-out observations.
- Saved and reloaded models produce consistent results.
- Exported feature rows preserve their originating environmental identifiers.
- Changing the cluster count produces an explicitly different output schema or model version.
- The same environmental observation is not unintentionally duplicated across satellites.

### Operational Smoke Tests

Test connectivity to each MariaDB instance, schema discovery, bounded extraction, and Parquet
output.

### Scientific Validation Tests

Check for target leakage, future weather joins, duplicated orbital solutions, unintended changes in
sample populations, inconsistent model splits, and clustering information leaking across
chronological partitions.

These tests should be run before reporting performance metrics.

## 12. Collaboration and Git Workflow

Keep infrastructure and analysis in small, reviewable changes.

Use separate Git branches for substantial independent work when practical, with explicit agreement
about shared dataset interfaces.

The environmental dataset schema should be reviewed before the project partner builds extensive
clustering logic against it.

The clustering-output contract should be reviewed before the forecasting workstream depends on it.

Suggested early commits:

- `build: add isolated ML analysis environment`
- `feat: add read-only research database connectors`
- `feat: export versioned orbital and weather datasets`
- `feat: implement K-Means environmental clustering`
- `feat: implement fuzzy C-means environmental clustering`
- `feat: export versioned weather clustering features`
- `test: validate clustering features and temporal alignment`
- `feat: add mean-motion persistence and XGBoost baselines`

All repository changes will be applied and pushed manually by the team. GitHub access from ChatGPT
is strictly read-only.

## 13. Immediate Action Items

### Infrastructure Owner

- [ ] Inventory the current SatelliteML Compose stack.
- [ ] Verify connectivity options for both databases.
- [ ] Implement the analysis environment.
- [ ] Create and test read-only database access.
- [ ] Establish shared dependencies and directory structure.
- [ ] Define the initial environmental dataset schema with the project partner.
- [ ] Export a small orbital sample and a small environmental sample.
- [ ] Document how to reproduce or access the sample datasets.

### Clustering Owner

- [ ] Review the environmental dataset contract.
- [ ] Identify the core weather features needed for the paper.
- [ ] Establish initial preprocessing and clustering evaluation criteria.
- [ ] Implement a preliminary K-Means experiment.
- [ ] Implement a preliminary Fuzzy C-Means experiment.
- [ ] Produce preliminary figures and cluster statistics.
- [ ] Export cluster IDs and FCM memberships using the agreed format.
- [ ] Document model settings and preprocessing artifacts.

### Joint

- [ ] Approve the revised research scope without BIRCH.
- [ ] Approve the derived clustering-feature storage approach.
- [ ] Review dataset coverage and limitations.
- [ ] Agree on the prediction target, initial horizon, and temporal split policy.
- [ ] Review preliminary results before full-scale training.
- [ ] Prepare a concise sample-results package for professor feedback.

## 14. Definition of Success

The infrastructure is ready for active ML development when:

- Both research databases can be accessed read-only from one reproducible environment.
- Existing ingestion and legacy database services continue working without disruption.
- The orbital and environmental Parquet interfaces are documented and validated.
- The clustering-output format is agreed upon and includes model provenance.
- Both team members can run independent experiments without altering database state.
- K-Means and FCM features can be joined to appropriate forecasting observations.
- Forecasting samples are constructed with explicit input and target timing.
- Training, validation, and test data remain isolated throughout preprocessing and model fitting.
- Results can be reproduced from saved configurations, dataset manifests, and fitted model
  artifacts.

**The near-term objective is not to finish every algorithm. It is to remove infrastructure
dependencies so both contributors can begin meaningful experiments immediately, then integrate their
results through stable, reproducible data interfaces.**
