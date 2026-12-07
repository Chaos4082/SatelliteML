
# SatelliteML — Environmental Clustering Onboarding

**Contributor:** Dominic Mohrhardt  
**Workstream:** Environmental clustering (K-Means and Fuzzy C-Means)  
**Status:** Initial exploratory pilot complete; forecasting-compatible clustering underway

## 1. Research Objective

SatelliteML investigates whether space-weather measurements improve predictions of future satellite
mean motion and whether clustering environmental conditions adds predictive information.

This workstream focuses on identifying environmental regimes using K-Means and Fuzzy C-Means (FCM).

The initial exploratory clustering experiment used the original 2025 NASA OMNI2 observations.

Subsequent forecasting-compatible clustering will use the corrected cadence-aware environmental
states, independently of satellite orbital records.

See the [Research Plan](research-plan.md) for the wider experiment and the [Clustering Integration
Review](clustering-integration-review.md) for the current methodological requirements and
integration contract.

## 2. Accessing the Environment

The shared compute host provides a dedicated JupyterLab container.

After connecting to the private network, open an SSH tunnel:

```bash
ssh -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:8889:127.0.0.1:8889 \
  SSH_TUNNEL_USER@FRAMEWORK_PRIVATE_ADDRESS
```

Open <http://127.0.0.1:8889/lab> and enter the Jupyter token provided privately by the
infrastructure owner.

The environment includes Python 3.14, NumPy, pandas, PyArrow, scikit-learn, scikit-fuzzy,
Matplotlib, and DuckDB.

### Important directories

| Path | Purpose | Access |
| --- | --- | --- |
| `/lab/workspaces` | Notebooks and working files | Read/write |
| `/lab/datasets` | Validated source datasets | Read-only |
| `/lab/results` | Clustering outputs and figures | Read/write |
| `/lab/models` | Fitted models and preprocessing artifacts | Read/write |

Files under these paths persist when the container restarts.

The project repository is maintained separately on GitHub. Do not assume that files in the Jupyter
workspace are automatically committed or pushed to GitHub.

Do not modify original datasets or store credentials in notebooks.

### Container identity and Git configuration

Your Linux username inside JupyterLab is `dominic`.

Your persistent home directory is `/home/dominic`. It contains personal configuration files,
including `.ssh/`, `.gitconfig`, Jupyter settings, and IPython settings.

Your persistent working directory is `/lab/workspaces`. Clone the SatelliteML GitHub repository here
and create notebooks and scripts inside that checkout.

These directories are separate from Adrien's container. They remain persistent when the containers
are rebuilt or recreated.

The JupyterLab terminal provides a Bash shell. To open one, use **File → New Launcher → Terminal**.
Do not select Python Console.

### GitHub setup

For first-time GitHub authentication, repository cloning, feature branches, commits, and pull
requests, see the [GitHub Development Guide](github-workflow.md).

Complete this setup before beginning development that you intend to commit to the shared repository.

### New: Historical orbital datasets (2025)

The project now includes a validated historical Space-Track TLE archive covering 2025, alongside the
existing NASA OMNI2 environmental dataset.

A canonical orbital dataset has also been generated, containing one representative record per exact
satellite/epoch combination.

These datasets support exploratory analysis of orbital changes and retrospective orbital-weather
relationships. They do not replace the independent environmental clustering workstream.

See the [2025 Dataset Guide](2025-datasets-guide.md) for dataset paths, access verification, DuckDB
examples, quality limitations, and research ideas.

**Access verified:** Both the original and canonical 2025 TLE datasets are readable from Dominic's
JupyterLab environment. See the [2025 Dataset Guide](2025-datasets-guide.md) for their locations and
examples.

## 3. Environmental Datasets

Two environmental representations are available.

### Original OMNI2 dataset

**Dataset:** `omni2_2025_v1`

```text
/lab/datasets/environmental/omni2_2025_v1/observations.parquet
```

- 8,760 hourly observations.
- 8,687 complete observations.
- Appropriate for reproducing the original exploratory clustering notebook.
- Not the reference representation for forecasting-compatible clustering.

### Corrected environmental-state dataset

**Dataset:** `weather_states_2025_v2`

```text
/lab/datasets/environmental/weather_states_2025_v2/observations.parquet
```

**Manifest:**

```text
/lab/datasets/environmental/weather_states_2025_v2/manifest.json
```

- 8,760 cadence-aware environmental states.
- 8,663 complete states.
- 96 partially missing states.
- One entirely missing state.
- Reference environmental representation for subsequent forecasting experiments.

**Access verified:** November 24, 2026, from both contributors' JupyterLab environments.

The dataset is mounted read-only. No additional source-data preparation is necessary.

### Environmental features

| Feature | Description | Units |
| --- | --- | --- |
| `bt_nt` | Interplanetary magnetic field magnitude | nT |
| `bz_gsm_nt` | GSM southward/northward magnetic field | nT |
| `proton_density_cm3` | Solar-wind proton density | cm^-3 |
| `solar_wind_speed_kms` | Solar-wind speed | km/s |
| `kp` | Planetary geomagnetic index | Dimensionless |
| `dst_nt` | Disturbance storm time index | nT |
| `ap` | Planetary geomagnetic index | Index units |
| `f107_sfu` | Solar radio flux | Solar flux units |

The revised dataset also includes:

- `weather_state_id`: Unique environmental-state identity.
- `state_time_utc`: UTC hour boundary represented by the state.
- `split`: Chronological partition.
- `missing_feature_count`: Number of missing environmental predictors.
- Measurement interval and source-row provenance fields.

Only the eight environmental predictors should participate in clustering.

### Important caveats

- Missing measurements are represented as nulls, not zero.
- Repeated geomagnetic or solar flux values are not independent measurements.
- Environmental states use completed nominal measurement intervals.
- Archived measurement timestamps do not establish historical operational availability.
- Clustering results are model-generated environmental representations, not physical ground-truth
  labels.

## 4. Verify Dataset Access

Use the dataset-verification code in Section 3 of the [Clustering Integration
Review](clustering-integration-review.md).

The expected chronological partition counts are:

| Partition | Dates (UTC) | States |
| --- | --- | ---: |
| Training | January 1 – August 31, 2025 | 5,832 |
| Validation | September 1 – October 31, 2025 | 1,464 |
| Test | November 1 – December 31, 2025 | 1,464 |

The expected Parquet SHA-256 fingerprint is:

```text
897453ac75f2cc7aa8f96bbb46418a951477019d6d8bdc47fcfa0f9e841b22ae
```

These partitions are established for the primary forecasting experiments and are no longer
provisional.

## 5. Revised Clustering Method

Preserve `UnsupervisedClusteringWeather.ipynb` as the original exploratory experiment.

Create a separate notebook for forecasting-compatible clustering.

Suggested filename:

```text
Notebooks/weather_clustering_v2.ipynb
```

The primary requirements are:

1. Load and verify `weather_states_2025_v2`.
2. Explicitly select the eight environmental predictors.
3. Fit preprocessing exclusively on eligible training states.
4. Use consistent preprocessing for K-Means and Fuzzy C-Means.
5. Evaluate candidate cluster counts using training and validation observations.
6. Select and document the clustering configurations.
7. Generate held-out assignments and memberships without refitting.
8. Publish versioned clustering outputs and fitted model artifacts.

Training-fitted median imputation followed by RobustScaler is the recommended starting preprocessing
configuration.

Under this policy, partially missing states remain eligible, while the entirely missing state
remains unassigned.

The original clustering metrics and visualization methods can largely be retained.

The complete methodological requirements, recommended configuration parameters, and acceptance
criteria are maintained in the [Clustering Integration Review](clustering-integration-review.md).

Do not use additional test-period information to select features, preprocessing, cluster counts,
initializations, or hyperparameters.

## 6. Required Clustering Output

The proposed primary export location is:

```text
/lab/results/weather-clustering/completed_intervals_v2/
├── weather_clusters.parquet
└── manifest.json
```

Fitted artifacts should be stored separately:

```text
/lab/models/weather-clustering/completed_intervals_v2/
├── preprocessor.joblib
├── kmeans.joblib
└── fcm_centers.npy
```

The clustering feature dataset must retain all 8,760 environmental-state identities.

Required fields:

| Field | Meaning |
| --- | --- |
| `weather_state_id` | Unique derived environmental-state identity |
| `state_time_utc` | State timestamp |
| `split` | Chronological partition |
| `environment_dataset_version` | `weather_states_2025_v2` |
| `clustering_run_id` | Experiment identifier |
| `kmeans_cluster` | Nullable categorical cluster identifier |
| `fcm_membership_0` ... | Full FCM membership vector |

The number of membership columns must match the selected FCM cluster count.

Missing assignments must remain explicitly represented.

The forecasting integration key is `weather_state_id`, not the original OMNI2 `weather_row_id`.

The complete output contract and manifest requirements are maintained in the [Clustering Integration
Review](clustering-integration-review.md).

## 7. Revised Deliverables and Handoff

The revised clustering handoff should include:

- A committed notebook containing reproducible training-only preprocessing and clustering.
- Evidence supporting the selected cluster counts.
- Cluster-size and feature-distribution summaries.
- Documented convergence and initialization settings.
- Saved fitted preprocessing and clustering artifacts.
- A versioned Parquet dataset containing assignments and membership coefficients.
- A manifest identifying the input dataset, model configuration, and generated artifacts.

Keep generated data and model artifacts outside GitHub.

When the experiment is complete, notify Adrien of the selected run identifier and output locations.

The current Docker mount configuration allows Adrien to access Dominic's experimental outputs
through `/lab/results/dominic` and `/lab/models/dominic`, subject to filesystem permissions.

The forecasting workstream will independently verify the generated artifacts before incorporating
them into the M0–M5 comparison.

## 8. Coordination

Before treating the clustering output as a final interface, agree with Adrien on:

- The selected environmental features.
- Missing-value and scaling policy.
- Chronological split definitions.
- Number of clusters.
- Output column names and model versioning.

Use GitHub for reviewed code and documentation changes.

Keep generated datasets, model artifacts, credentials, and large intermediate outputs outside Git.

The initial objective is to demonstrate a reproducible clustering pipeline, not to claim that
identified clusters necessarily represent physically distinct space-weather regimes.
