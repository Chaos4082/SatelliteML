
# SatelliteML — Environmental Clustering Onboarding

**Contributor:** Dominic Mohrhardt  
**Workstream:** Environmental clustering (K-Means and Fuzzy C-Means)  
**Status:** Initial pilot

## 1. Research Objective

SatelliteML investigates whether space-weather measurements improve predictions of future satellite
mean motion and whether clustering environmental conditions adds predictive information.

This workstream focuses on identifying environmental regimes using K-Means and Fuzzy C-Means (FCM).

The initial clustering dataset contains NASA OMNI2 observations, independent of satellite orbital
records.

See [Research Plan](research-plan.md) for the wider experiment.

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

## 3. Initial Dataset

**Dataset:** `omni2_2025_v1`

**Parquet file:**

```text
/lab/datasets/environmental/omni2_2025_v1/observations.parquet
```

**Manifest:**

```text
/lab/datasets/environmental/omni2_2025_v1/manifest.json
```

**Source:** NASA hourly OMNI2, calendar year 2025.

**Validated observations:** 8,760 hourly rows.

**Complete observations:** 8,687 with all eight selected weather measurements present.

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

Other columns include:

- `weather_row_id`: Unique, stable source-row identity.
- `time_utc`: Hourly observation timestamp.
- `source`: Source identifier.
- `available_at_utc`: Unknown for these retrospective records.
- `missing_feature_count`: Number of missing selected features.

### Important caveats

- Missing measurements are represented as nulls, not zero.
- Kp and ap are three-hour indices; F10.7 is a daily measurement.
- Repeated index values do not represent independent measurements.
- The data is retrospective. Observation time alone does not establish when a final historical
  measurement was available.
- The 2025 OMNI2 dataset overlaps the 2025 historical TLE archive, enabling retrospective
  orbital-weather analysis. The definitive time-aligned forecasting samples have not yet been
  generated.

## 4. First Notebook: Verify Data Access

Create a notebook in `/lab/workspaces`.

Run:

```python
from pathlib import Path
import pandas as pd

dataset = Path(
    "/lab/datasets/environmental/omni2_2025_v1"
)

df = pd.read_parquet(dataset / "observations.parquet")

print("Rows:", len(df))
print("Date range:", df["time_utc"].min(), df["time_utc"].max())
print(df.isna().sum())

assert len(df) == 8760

df.head()
```

If this succeeds, the environment and dataset access are working.

## 5. Initial Clustering Method

Use these eight features as the starting feature set.

Begin with exploratory analysis:

1. Inspect missing-value distributions and basic statistics.
2. Plot the feature distributions and correlations.
3. Identify strongly correlated variables.
4. Examine extreme geomagnetic conditions.
5. Propose appropriate missing-value handling and scaling.

For the initial pilot, use chronological partitions:

| Partition | Dates (UTC) |
| --- | --- |
| Training | January 1 – August 31, 2025 |
| Validation | September 1 – October 31, 2025 |
| Test | November 1 – December 31, 2025 |

These dates are provisional and must be reviewed before the final forecasting experiments.

Fit imputation and scaling using training data only. Apply the fitted transformations to validation
and test data.

### K-Means

- Start with several cluster counts, such as 2–6.
- Fit on training observations only.
- Record initialization, random seed, and preprocessing.
- Evaluate cluster distributions, silhouette scores where appropriate, stability, and physical
  interpretability.
- Predict validation and test cluster assignments using the training-fitted model.

### Fuzzy C-Means

- Use the same preprocessed observations as K-Means.
- Initially evaluate the same candidate cluster counts.
- Record fuzziness parameter `m`, initialization, convergence tolerance, maximum iterations, and
  random seed.
- Preserve membership coefficients, not only hard assignments.
- Use the fitted cluster centers to predict memberships for validation and test observations.

Do not use the final test partition to select cluster count, features, preprocessing, or
hyperparameters.

## 6. Required Clustering Output

Cluster-derived features must remain separate from the original environmental dataset.

A proposed output file is:

```text
/lab/results/weather-clustering/pilot_v1/weather_clusters.parquet
```

Include the following columns:

| Field | Meaning |
| --- | --- |
| `weather_row_id` | ID from the source Parquet dataset |
| `time_utc` | Original observation timestamp |
| `environment_dataset_version` | `omni2_2025_v1` |
| `clustering_run_id` | Identifier for the fitted experiment |
| `split` | `train`, `validation`, or `test` |
| `kmeans_cluster` | Integer hard-cluster identifier |
| `fcm_membership_0` ... | Fuzzy membership coefficients |

The number of FCM membership columns must equal the fitted number of clusters.

Requirements:

- Preserve source identifiers and timestamps.
- Ensure each exported observation has a unique `weather_row_id`.
- Use integer cluster IDs as categorical labels.
- Ensure FCM membership coefficients lie between 0 and 1.
- Ensure memberships sum to approximately 1 per observation.
- Document excluded rows, if any.
- Record the exact preprocessing and fitted model versions.
- Do not refit clustering on validation or test observations.

Cluster IDs are arbitrary. Cluster 0 in one fitted model does not necessarily correspond to cluster
0 in another.

## 7. Initial Deliverables

The first clustering handoff should include:

- A notebook covering exploration and preprocessing.
- A K-Means clustering experiment.
- A Fuzzy C-Means clustering experiment.
- Cluster-size and feature-distribution summaries.
- Evidence supporting the candidate cluster count.
- The selected fitted preprocessing and clustering artifacts.
- A versioned Parquet output containing cluster assignments and FCM memberships.
- A manifest recording dataset version, temporal splits, feature selection, hyperparameters, random
  seeds, and validation results.

The full forecasting integration will occur later, after suitable orbital prediction samples and
overlapping weather observations are prepared.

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
