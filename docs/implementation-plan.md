# SatelliteML — Infrastructure and Implementation Plan

**Status:** Proposed implementation plan  
**Date:** November 10, 2026  
**Related document:** SatelliteML — Proposed Research Plan

## 1. Implementation objective

Establish a shared, reproducible Python machine-learning environment that can:

1. Read from both existing satellite research databases without modifying their contents.
2. Extract and validate orbital and space-weather data.
3. Produce versioned, ML-ready Parquet datasets.
4. Support independent development of clustering and forecasting experiments.
5. Reproduce analyses across machines without committing large datasets or database credentials to
   Git.

The immediate priority is to provide a functional data interface and a small validated dataset so
both team members can begin implementing algorithms.

## 2. Existing infrastructure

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

## 3. Recommended database connectivity

### Design decision

Add an **analysis service** to the SatelliteML Docker Compose configuration.

This is a Python execution environment, not another database server.

The analysis service should join:

- The existing SatelliteML database network.
- The existing WrightStateSatResearch internal Docker network.

Use Docker's existing internal networking, rather than exposing the newer MariaDB service to the LAN
or Internet.

Configure two independently named database connections:

| Connection | Database | Access |
| --- | --- | --- |
| `legacy` | `satellite_ai` | Read-only |
| `historical` | `satellite_ai_v2` | Read-only |

Use unique container names or explicitly configured DNS aliases for the endpoints. Both Compose
stacks have a service called `db`, so relying on that hostname while connected to both networks
could resolve ambiguously.

**Important:** Actual Docker network names, aliases, and container connectivity must be inspected
before writing the final Compose configuration. Do not assume naming conventions are stable.

### Credentials and permissions

Create dedicated read-only MariaDB accounts in both instances, limited to the respective research
database.

Grant only the privileges required for querying data, such as `SELECT` and `SHOW VIEW`.

Do not reuse ingestion credentials or database root accounts for analysis.

Store connection settings and passwords in an untracked local environment file. Provide an
`.env.example` containing placeholders only.

The existing old and new database containers should remain untouched except for explicitly approved
read-only account configuration or a necessary, reviewed networking adjustment.

### Development workflow

Prefer one-off commands through the analysis service:

- Dataset extraction.
- Schema validation.
- Data-quality reports.
- Tests.
- ML experiments.
- Reproducible result generation.

Avoid permanently running a model-training service unless there is an actual need.

An interactive environment can be added later if desired.

## 4. Proposed project structure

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
│       ├── forecasting/
│       └── evaluation/
├── experiments/
│   ├── weather_clustering/
│   ├── mean_motion_forecasting/
│   └── autoencoder/
├── tests/
│   ├── fixtures/
│   ├── unit/
│   └── integration/
└── docs/
    ├── data_sources.md
    ├── dataset_contracts.md
    ├── methodology.md
    └── development.md
```

Large datasets, model checkpoints, and intermediate outputs will not be committed to Git.

Proposed host storage:

```text
/srv/satelliteml/
├── mariadb/            # Existing legacy database: preserve
├── datasets/
│   ├── environmental/
│   ├── orbital/
│   ├── forecasting/
│   └── legacy/
├── results/
└── models/
```

The precise storage layout can be adjusted to match existing directories.

## 5. Python dependencies

Start with a CPU-compatible Python environment containing:

| Dependency | Purpose |
| --- | --- |
| NumPy, pandas | Numerical processing and analysis |
| DuckDB, PyArrow | Parquet export, efficient querying, columnar data |
| MariaDB connector or SQLAlchemy Core | Read-only database access |
| scikit-learn | K-Means, BIRCH, preprocessing, evaluation |
| scikit-fuzzy | Fuzzy C-Means |
| XGBoost | Supervised forecasting experiments |
| Matplotlib | Figures and result visualization |
| pytest | Automated tests |
| PyTorch | Denoising autoencoder, added when needed |

Use a standard `pyproject.toml` and reproducible dependency versions.

GPU support is not required for the initial clustering or XGBoost experiments. Avoid introducing
ROCm/CUDA-specific dependencies until a demonstrated workload warrants them.

## 6. Dataset contracts

This is the most important interface between our respective workstreams.

We should produce **several purpose-specific datasets**, rather than one giant all-purpose fused
table.

### 6.1 Environmental observations

Suggested output:

`environmental/environment_hourly.parquet`

**Grain:** One observation per environmental timestamp and source-defined aggregation interval.

Representative fields:

| Field | Description |
| --- | --- |
| `time_utc` | Canonical observation timestamp |
| `source` | NOAA SWPC, NASA OMNI2, or other verified source |
| `available_at_utc` | Earliest supported availability timestamp, if known |
| `kp`, `ap` | Geomagnetic indicators |
| `solar_wind_speed_kms` | Solar-wind speed |
| `proton_density_cm3` | Solar-wind proton density |
| `f107_sfu` | Solar radio flux |
| `xray_flux` | Solar X-ray flux where available |
| `missing_feature_count` | Number of missing requested features |
| `quality_flags` | Source and alignment qualifications |

Weather fields must retain correct units and missing-value semantics.

Not every source supports every field. In particular, historical OMNI2 and recent SWPC data must not
be assumed to have identical schemas.

**Used by:** K-Means, Fuzzy C-Means, BIRCH, environmental exploratory analysis, and weather-derived
feature construction.

Do not replicate each weather observation for every satellite when fitting clustering models.

### 6.2 Orbital solution history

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

### 6.3 Mean-motion forecasting samples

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
- Target mean motion.
- Target change in mean motion.
- Sample quality and provenance fields.
- Chronological split assignment.

The target must come from a later eligible orbital solution. The same underlying solution must not
appear as separate independent samples simply because it was repeatedly fused or downloaded.

Weather features will be selected using an explicit time-alignment policy. Historical observations
unavailable at the forecast origin must be excluded or clearly identified as retrospective.

**Used by:** Persistence baseline and all XGBoost configurations.

Cluster assignments and membership values should be generated from the fitted training-period
clustering models, then added through a reproducible feature-transformation step.

### 6.4 Legacy fused samples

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

## 7. Standard dataset representation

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

Rebuilding the same dataset version should produce equivalent observations under the documented
rules.

## 8. Data-quality and leakage controls

Before using a dataset for model training, verify:

1. Each orbital input/target pair references distinct eligible GP solutions.
2. Inputs precede targets under the selected availability-time policy.
3. No future weather observations enter historical features.
4. Repeated GP downloads do not inflate effective sample size.
5. Weather observations are clustered independently of satellite replication.
6. Missingness, data gaps, stale orbital elements, and invalid numerical values are reported.
7. Chronological train/validation/test partitions do not share leaked targets.
8. Feature preprocessing is fitted only on training data.
9. Cluster labels and memberships are generated using training-fitted cluster models.
10. Dataset manifests identify the exact source and preparation procedure.

For historical imports, distinguish published GP creation times from locally observed first-seen
times. Do not silently treat archived weather products as if their final values had necessarily been
available operationally at that instant.

## 9. Parallel development responsibilities

### Initial shared infrastructure

**Suggested owner: Adrien**

- Analysis-container integration with both MariaDB networks.
- Dedicated read-only database connections.
- Shared project configuration and dependencies.
- Common Parquet export and dataset manifests.
- Foundational unit and integration tests.
- Documentation for running extraction and analysis.

The other team member should review the proposed dataset contracts before they are finalized.

### Workstream A: Orbital forecasting

**Suggested primary owner: Adrien**

- Inspect orbital-solution history.
- Define and validate GP prediction-pair construction.
- Analyze practical forecast horizons.
- Implement persistence and orbital-only XGBoost.
- Document target timing and leakage rules.

### Workstream B: Environmental clustering

**Suggested primary owner: Project partner**

- Review available SWPC and OMNI2 weather fields.
- Perform initial environmental exploration.
- Implement K-Means and Fuzzy C-Means.
- Select and justify cluster counts.
- Evaluate BIRCH and compare cluster representations.
- Produce preliminary figures and regime descriptions.

### Joint integration and evaluation

**Both team members**

- Agree on final dataset filters and temporal splits.
- Integrate weather and cluster features into XGBoost.
- Run and review the six main configurations.
- Define and evaluate the autoencoder experiment.
- Cross-check results, figures, and manuscript claims.
- Share preliminary findings with the professor.

Assignments are proposals and can be redistributed based on availability, interest, or workload.

## 10. Implementation sequence

### Phase 0 — Confirm infrastructure and freeze interfaces

**Goal:** Make the two databases queryable from one development environment.

Tasks:

- Inspect current SatelliteML Compose configuration.
- Identify the actual Docker networks used by both database containers.
- Confirm database names, supported connection methods, and table schemas.
- Approve and create independent read-only accounts.
- Add the analysis service and configuration templates.
- Verify both database connections.
- Add a smoke test that queries each database without writing.

**Acceptance:** One command launches an analysis environment and successfully reads a small sample
from each database.

### Phase 1 — Minimal shared dataset pipeline

**Goal:** Enable both team members to start analysis.

Tasks:

- Implement bounded, streaming database queries.
- Build initial orbital and environmental exporters.
- Establish Parquet schemas and dataset manifests.
- Produce small representative datasets.
- Validate types, units, timestamps, and duplicates.
- Commit code and configuration templates, not datasets.

**Acceptance:** Both team members can reproduce the same representative Parquet exports and begin
independent experiments.

### Phase 2 — Preliminary experiments in parallel

**Goal:** Produce meaningful early results.

Workstream A: GP solution pairing, persistence baseline, and orbital-only XGBoost.

Workstream B: Weather exploration, K-Means, Fuzzy C-Means, and BIRCH.

**Acceptance:** Reproducible baseline metrics and at least one validated clustering comparison are
available for instructor feedback.

### Phase 3 — Integrated research experiments

**Goal:** Answer the primary research question.

Tasks:

- Fix the forecasting horizon and sample eligibility rules.
- Finalize chronological dataset partitions.
- Train clustering models using training-period weather only.
- Add cluster features to forecasting samples.
- Evaluate M0–M5 and persistence.
- Measure performance by environmental regime and relevant satellite categories.

**Acceptance:** Comparable forecasting metrics and diagnostic figures are generated for all core
model configurations.

### Phase 4 — Supplementary analysis and report preparation

**Goal:** Complete the wider course scope and produce final evidence.

Tasks:

- Define and evaluate the denoising autoencoder.
- Compare results on older and newer data where feasible.
- Document sensitivity to weather coverage, forecast horizon, and source-quality filters.
- Freeze dataset versions and experiment configurations.
- Produce final manuscript figures and tables.

**Acceptance:** Reproducible results, limitations, and source documentation support the final
report.

## 11. Testing strategy

### Unit tests

Use synthetic records to verify timestamp selection, GP deduplication, forecast-pair construction,
missing values, split eligibility, and dataset schema validation.

### Database integration tests

Use small fixtures or disposable database instances to verify SQL behavior and read-only query code.

Never run destructive fixtures against the live research databases.

### Operational smoke tests

Test connectivity to each MariaDB instance, schema discovery, bounded extraction, and Parquet
output.

### Scientific validation tests

Check for target leakage, future weather joins, duplicated orbital solutions, unintended changes in
sample populations, and inconsistent model splits.

These tests should be run before reporting performance metrics.

## 12. Collaboration and Git workflow

Keep infrastructure and analysis in small, reviewable changes.

Use separate Git branches for substantial independent work when practical, with explicit agreement
about shared dataset interfaces.

Suggested early commits:

- `build: add isolated ML analysis environment`
- `feat: add read-only research database connectors`
- `feat: export versioned orbital and weather datasets`
- `test: validate temporal joins and forecast sample construction`
- `feat: implement preliminary environmental clustering`
- `feat: add mean-motion persistence and XGBoost baselines`

All repository changes will be applied and pushed manually by the team. GitHub access from ChatGPT
is strictly read-only.

## 13. Immediate action items

**Infrastructure owner**

- [ ] Inventory the current SatelliteML Compose stack.
- [ ] Verify connectivity options for both databases.
- [ ] Implement the analysis environment.
- [ ] Create and test read-only database access.
- [ ] Establish the shared project dependencies and directory structure.
- [ ] Export a small orbital sample and a small environmental sample.

**Clustering owner**

- [ ] Review the environmental dataset contract.
- [ ] Identify the core weather features needed for the paper.
- [ ] Prepare a preliminary K-Means and Fuzzy C-Means experiment.
- [ ] Define initial clustering evaluation criteria.

**Joint**

- [ ] Approve the research plan.
- [ ] Review dataset coverage and limitations.
- [ ] Agree on the prediction target, initial horizon, and temporal split policy.
- [ ] Review preliminary results before full-scale training.

## 14. Definition of success

The infrastructure is ready for active ML development when:

- Both research databases can be accessed read-only from one reproducible environment.
- Existing ingestion and legacy database services continue working without disruption.
- The orbital and environmental Parquet interfaces are documented and validated.
- Both team members can run independent experiments without altering database state.
- Forecasting samples are constructed with explicit input and target timing.
- Results can be reproduced from saved configurations and dataset manifests.

**The near-term objective is not to finish every algorithm. It is to remove infrastructure
dependencies so both contributors can begin meaningful experiments immediately.**
