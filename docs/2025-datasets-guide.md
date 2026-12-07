# SatelliteML — 2025 Dataset Guide

**For:** SatelliteML contributors  
**Updated:** November 27, 2026

**Status:** Final M0–M5 forecasting comparison complete

## 1. Project Status

SatelliteML investigates whether space-weather measurements improve predictions of future satellite
mean motion, and whether environmental clustering adds useful predictive information.

The project completed historical data ingestion, orbital canonicalization, forecast pairing, weather
alignment, training-only clustering, and the final M0–M5 XGBoost comparison.

| Dataset | Rows | Purpose |
| --- | ---: | --- |
| `omni2_2025_v1` | 8,760 | Original NASA OMNI2 environmental observations |
| `space_track_tle_2025_v1` | 20,779,601 | Complete historical orbital-element archive |
| `space_track_tle_2025_canonical_v1` | 17,644,640 | One representative per satellite and exact epoch |
| `forecast_pairs_2025_v1` | 6,843,349 | Authoritative orbital forecasting population |
| `forecast_weather_2025_v1` | 6,843,349 | Historical preceding-hour weather alignment |
| `weather_states_2025_v2` | 8,760 | Corrected cadence-aware environmental states |
| `forecast_weather_2025_v2` | 6,843,349 | Reference weather-enhanced forecasting dataset |
| `c2-km3-fcm2-20261127T010945776911Z` | 8,760 | Original training-only cluster features for the M0–M5 comparison |
| `c2-km4-fcm3-20261127T225324289026Z` | 8,760 | Training-only cluster features for the validation sensitivity analysis |

The orbital archive contains 31,711 distinct NORAD catalog IDs.

The original TLE dataset passed an independent integrity audit. Canonical v1 passed its internal
consistency checks, while comprehensive independent canonical verification remains pending.

The forecasting-pair dataset has undergone additional integrity and source-record checks.

The revised weather-enhanced forecasting dataset preserves all original forecast pairs and removes
the identified nominal environmental measurement-time violations.

The final comparison joins the archived forecast and clustering artifacts described below. See [the
final results](analysis-and-paper-planning-notes.md#final-comparison-with-frozen-models).

The corrected environmental-state dataset is available from both contributors' JupyterLab
environments.

The datasets and serialized model artifacts are not stored in GitHub.

## 2. Accessing the Environment

The project provides separate JupyterLab environments for each contributor.

For Dominic:

1. Connect to the existing private network.
2. Follow the SSH tunnel instructions in [Clustering Onboarding](clustering-onboarding.md).
3. Open `http://127.0.0.1:8889/lab`.
4. Open a notebook or terminal inside JupyterLab.

The important mounted directories are:

| Path | Purpose |
| --- | --- |
| `/lab/datasets` | Shared source datasets, mounted read-only |
| `/lab/workspaces` | Personal code and notebooks |
| `/lab/results` | Personal experiment results |
| `/lab/models` | Personal saved models |

Both contributors mount the same host dataset directory at `/lab/datasets`, with read-only access.

The results, models, and workspace mounts are contributor-specific.

Dominic's results and models directories are nested within the corresponding directories mounted
into Adrien's environment. Subject to filesystem permissions, this allows Adrien to consume
Dominic's completed experimental outputs directly.

| Dominic's container | Corresponding path in Adrien's container |
| --- | --- |
| `/lab/results/` | `/lab/results/dominic/` |
| `/lab/models/` | `/lab/models/dominic/` |

This arrangement should not be interpreted as a general bidirectional shared workspace.

Keep original and published datasets unchanged. Write new experimental outputs to the appropriate
personal results or models directory.

Shared environmental-state access and Dominic's output directory permissions were verified on
November 24, 2026.

For Git setup, use [GitHub Development Guide](github-workflow.md).

## 3. Available 2025 Datasets

### NASA OMNI2

**Version:** `omni2_2025_v1`

**Parquet:**

`/lab/datasets/environmental/omni2_2025_v1/observations.parquet`

**Manifest:**

`/lab/datasets/environmental/omni2_2025_v1/manifest.json`

The dataset contains 8,760 hourly records and eight selected environmental features. Of these, 8,687
records have all eight selected features present.

Relevant columns include:

- `time_utc`
- `bt_nt`
- `bz_gsm_nt`
- `proton_density_cm3`
- `solar_wind_speed_kms`
- `kp`
- `dst_nt`
- `ap`
- `f107_sfu`
- `missing_feature_count`

See [Clustering Onboarding](clustering-onboarding.md) for the clustering methodology and feature
definitions.

### Original Space-Track TLE archive

**Version:** `space_track_tle_2025_v1`

**Parquet:**

`/lab/datasets/orbital/space_track_tle_2025_v1/observations.parquet`

**Manifest:**

`/lab/datasets/orbital/space_track_tle_2025_v1/manifest.json`

This dataset contains all 20,779,601 source TLE pairs. It preserves the original TLE text and
records parsing and checksum information.

Important columns:

| Column | Description |
| --- | --- |
| `source_pair_no` | Original record position in the source archive |
| `norad_id` | Satellite catalog identifier |
| `epoch_utc` | TLE orbital epoch |
| `mean_motion_rev_day` | Mean motion, revolutions per day |
| `inclination_deg` | Orbital inclination |
| `raan_deg` | Right ascension of ascending node |
| `eccentricity` | Orbital eccentricity |
| `arg_perigee_deg` | Argument of perigee |
| `mean_anomaly_deg` | Mean anomaly |
| `bstar` | TLE BSTAR drag-related parameter |
| `orbital_parse_ok` | Whether the orbital-field parser succeeded |
| `orbital_physical_ok` | Whether the original exporter's basic range check passed |
| `checksum_flags` | Bitmask recording checksum exceptions |
| `line1`, `line2` | Original TLE text |
| `available_at_utc` | Unknown; null for all observations |

The original exporter reported two orbital parse failures and twenty angular-range warnings. All
source records were preserved. The twenty warnings arose from valid 360-degree angular endpoints
rejected by the original validation rule.

### Canonical TLE dataset

**Version:** `space_track_tle_2025_canonical_v1`

**Shared Parquet location:**

`/lab/datasets/orbital/space_track_tle_2025_canonical_v1/observations.parquet`

**Shared manifest location:**

`/lab/datasets/orbital/space_track_tle_2025_canonical_v1/manifest.json`

**Availability:** Both the original and canonical 2025 TLE datasets have been published to the
shared, read-only dataset directory.

Access was verified from Dominic's JupyterLab container:

| Dataset | Verified readable rows |
| --- | ---: |
| `space_track_tle_2025_v1` | 20,779,601 |
| `space_track_tle_2025_canonical_v1` | 17,644,640 |

These checks confirm readability and expected Parquet row counts. Independent SHA-256 verification
of the shared canonical copy remains pending.

Canonical v1 contains 17,644,640 observations, with one representative per exact `(norad_id,
epoch_utc)` combination.

Representative selection prioritizes successful parsing, valid checksums, and then the lowest
source-pair number.

Additional columns include:

- `source_records_at_epoch`: Number of original records sharing this satellite and exact epoch.
- `mean_motion_spread_rev_day`: Difference between the maximum and minimum mean motion among those
  records.

Canonicalization does not merge near-coincident but different timestamps. It also does not establish
which TLE was published first or which orbital solution is most accurate.

**Recommendation:** Prefer canonical v1 for exploratory work involving orbital history over time.
Use the original dataset when investigating source-level differences, checksums, or multiple TLEs at
the same epoch.

### Cadence-aware environmental states

**Version:** `weather_states_2025_v2`

**Shared Parquet:**

```text
/lab/datasets/environmental/weather_states_2025_v2/observations.parquet
```

**Shared manifest:**

```text
/lab/datasets/environmental/weather_states_2025_v2/manifest.json
```

**Availability:** Verified from both contributors' JupyterLab environments on November 24, 2026.

**Alignment policy:** `completed_intervals_v2`

**Parquet SHA-256:**

```text
897453ac75f2cc7aa8f96bbb46418a951477019d6d8bdc47fcfa0f9e841b22ae
```

This dataset contains 8,760 derived hourly environmental states.

Each state represents measurements selected according to completed nominal measurement intervals:

| Feature group | Source measurement |
| --- | --- |
| Hourly environmental measurements | Previous completed UTC hourly interval |
| Kp and ap | Latest completed three-hour interval |
| F10.7 | Previous UTC calendar day's measurement |

The dataset retains the eight original environmental predictors and includes:

| Column | Purpose |
| --- | --- |
| `weather_state_id` | Unique derived environmental-state identifier |
| `state_time_utc` | UTC hour boundary represented by the state |
| `split` | Chronological partition |
| `hourly_interval_start_utc` | Beginning of the selected hourly interval |
| `hourly_interval_end_utc` | End of the selected hourly interval |
| `geomagnetic_interval_start_utc` | Beginning of the selected three-hour interval |
| `geomagnetic_interval_end_utc` | End of the selected three-hour interval |
| `f107_source_day_utc` | Source date of the selected solar flux measurement |
| `f107_nominal_measurement_utc` | Nominal measurement timestamp |
| `hourly_source_row_id` | Original OMNI2 hourly source identity |
| `geomagnetic_source_row_id` | Original OMNI2 geomagnetic source identity |
| `f107_source_row_id` | Original OMNI2 solar flux source identity |
| `missing_feature_count` | Number of missing environmental predictors |

Coverage:

| Partition | States | Complete | Partially missing | Entirely missing |
| --- | ---: | ---: | ---: | ---: |
| Training | 5,832 | 5,755 | 76 | 1 |
| Validation | 1,464 | 1,451 | 13 | 0 |
| Test | 1,464 | 1,457 | 7 | 0 |
| Total | 8,760 | 8,663 | 96 | 1 |

**Recommendation:** Use this dataset for all subsequent forecasting-compatible environmental
clustering and raw-weather experiments.

The original OMNI2 dataset remains appropriate for historical exploratory analysis.

See [Clustering Integration Review](clustering-integration-review.md) for preprocessing, clustering,
and export requirements.

### Original forecasting-pair dataset

**Version:** `forecast_pairs_2025_v1`

**Location in Adrien's environment:**

```text
/lab/results/forecasting/forecast_pairs_2025_v1/
```

The directory contains twelve monthly Parquet files and a manifest.

**Generator:** `scripts/build_forecast_pairs.py`

The dataset contains 6,843,349 input/target pairs constructed from canonical TLE observations.

Forecast-pair construction:

- Select the first eligible TLE per satellite and UTC hour.
- Search for a future eligible TLE between 23 and 25 hours later.
- Select the target nearest to the intended 24-hour forecast horizon.
- Resolve matching ties deterministically.
- Require input and target observations to remain within the same chronological partition.

The supervised target is `delta_mean_motion`, the difference between target and input mean motion in
revolutions per day.

The four orbital predictors are:

- `mean_motion_rev_day`
- `eccentricity`
- `inclination_deg`
- `bstar`

Forecast-pair counts:

| Partition | Dates (UTC) | Pairs |
| --- | --- | ---: |
| Training | January–August 2025 | 4,363,111 |
| Validation | September–October 2025 | 1,147,047 |
| Test | November–December 2025 | 1,333,191 |
| Total | Calendar year 2025 | 6,843,349 |

This is the authoritative orbital forecasting population for M0–M5.

### Historical weather-enhanced forecasting dataset

**Version:** `forecast_weather_2025_v1`

**Location in Adrien's environment:**

```text
/lab/results/forecasting/forecast_weather_2025_v1.parquet
```

This dataset preserves the original forecast pairs and adds environmental measurements using the
historical preceding-hour alignment policy.

Subsequent investigation identified nominal future measurement information in the selected Kp, ap,
and F10.7 values.

This dataset is retained for reproducing the historical M1 experiment. It is not the reference
environmental representation for subsequent forecasting experiments.

### Revised weather-enhanced forecasting dataset

**Version:** `forecast_weather_2025_v2`

**Location in Adrien's environment:**

```text
/lab/results/forecasting/forecast_weather_2025_v2/
├── part_01.parquet
├── ...
├── part_12.parquet
└── manifest.json
```

**Generator:** `Notebooks/03_xgboost_weather_comparison.ipynb`

**Manifest SHA-256:**

```text
ecfde049fb3d7bb7c8b1dd8eda80d008aa11e82ba140b10b07110c3e239a5986
```

The dataset contains 6,843,349 forecast pairs and 33 columns.

All thirteen original orbital forecasting columns are preserved exactly. Each forecasting pair
references a cadence-aware environmental state selected using its UTC input hour.

The eight environmental predictors use the `weather_` column prefix.

Important integration fields include:

- `weather_state_id`
- `weather_state_time_utc`
- `weather_missing_feature_count`

Coverage:

| Partition | Complete weather | Partially missing | Entirely missing |
| --- | ---: | ---: | ---: |
| Training | 4,312,897 | 50,198 | 16 |
| Validation | 1,140,033 | 7,014 | 0 |
| Test | 1,327,224 | 5,967 | 0 |

All dataset integrity checks passed, including:

- Exact preservation of original forecast rows.
- Zero unmatched environmental states.
- Zero chronological partition mismatches.
- Zero incorrect state timestamps.
- Zero identified nominal future-measurement violations.
- Zero environmental-state value mismatches.

Both initial publication and subsequent reuse verification succeeded.

Notebook 05 uses this dataset for all M0–M5 configurations and joins clustering features by
`weather_state_id`.

### Final training-only clustering features (C2)

Notebook 04 fits preprocessing, K-means, and fuzzy C-means on 5,831 eligible training weather
states. Both exports contain 8,760 unique `weather_state_id` values, including one unassigned state
with null cluster features. The forecast join retains all 16 training pairs linked to that state.

| Configuration | K-means clusters | Fuzzy C-means clusters | Archived run ID |
| --- | ---: | ---: | --- |
| Original M0–M5 comparison | 3 | 2 | `c2-km3-fcm2-20261127T010945776911Z` |
| Validation sensitivity analysis | 4 | 3 | `c2-km4-fcm3-20261127T225324289026Z` |

The sensitivity analysis uses the cluster counts from Dominic's full-year exploratory analysis,
fitted here on the same training weather states as the original comparison. Notebook 05 compares the
counts on validation. The November–December held-out results use the original counts.

Each run stores `weather_clusters.parquet` and `manifest.json` under
`/lab/results/weather-clustering/completed_intervals_v2/<run_id>/`. The manifest records the source
weather-state fingerprint, feature schema, split coverage, and output checksums. It also identifies
the fitted artifacts under `/lab/models/weather-clustering/completed_intervals_v2/<run_id>/`.

### Replay or regenerate the final comparison

- **Replay the archived comparison.** Run [notebook
  05](../Notebooks/05_xgboost_clustering_comparison.ipynb) in Adrien's JupyterLab environment with
  `/lab/results/forecasting/forecast_weather_2025_v2/` and both C2 results directories listed above.
  Notebook 05 verifies the forecast files and both clustering exports, then aligns their features by
  weather state identifier. Replay reads the exported clustering features and manifests. Each
  contributor has a separate `/lab/results` mount, so confirm access to these directories before
  running the notebook.
- **Regenerate missing inputs.** If the weather states or weather-enhanced forecast pairs are
  missing, use the corresponding v2 sections of [notebook
  03](../Notebooks/03_xgboost_weather_comparison.ipynb). Verify the published artifacts and ensure
  the weather-state Parquet and manifest under `/lab/datasets/environmental/weather_states_2025_v2/`
  match the forecast manifest. Keep existing archives available for replay.
- **Regenerate the clustering exports.** With the verified v2 inputs, run [notebook
  04](../Notebooks/04_weather_clustering_validation.ipynb) through export for each configuration you
  need. Set `kmeans_k, fcm_k` to `3, 2` for the original comparison and `4, 3` for the sensitivity
  analysis. Each export prints a new run ID. After verifying the outputs, update `run_id` and
  `alternative_run_id` in notebook 05 as applicable. If you regenerated the v2 inputs, review the
  weather-state checksum pin in notebook 03 and the forecast manifest checksum pins in notebooks 03
  and 05 before evaluating the new runs.

## 4. Verify Dataset Access

Run this in a JupyterLab notebook:

```python
from pathlib import Path
import pyarrow.parquet as pq

datasets = {
    "OMNI2": (
        Path("/lab/datasets/environmental/omni2_2025_v1"),
        8_760,
    ),
    "Cadence-aware environmental states": (
        Path(
            "/lab/datasets/environmental/"
            "weather_states_2025_v2"
        ),
        8_760,
    ),
    "TLE source": (
        Path("/lab/datasets/orbital/space_track_tle_2025_v1"),
        20_779_601,
    ),
    "TLE canonical": (
        Path(
            "/lab/datasets/orbital/"
            "space_track_tle_2025_canonical_v1"
        ),
        17_644_640,
    ),
}

for name, (directory, expected_rows) in datasets.items():
    parquet = directory / "observations.parquet"
    manifest = directory / "manifest.json"

    try:
        rows = pq.read_metadata(parquet).num_rows
        assert rows == expected_rows
        assert manifest.is_file()
        print(f"{name}: OK, {rows:,} rows")
    except (OSError, AssertionError) as exc:
        print(f"{name}: NOT READY ({exc})")
```

If a dataset is missing or inaccessible, ask the host administrator to verify its shared mount and
permissions. Do not attempt to regenerate or overwrite the original data.

These checks establish readability and expected Parquet row counts.

For the cadence-aware environmental dataset, the clustering notebook should additionally verify the
exact SHA-256 fingerprint, alignment policy, unique state identifiers, and chronological partition
counts.

A complete verification example is provided in [Clustering Integration
Review](clustering-integration-review.md).

## 5. Explore Satellite Orbital History

The orbital datasets are large. DuckDB is recommended for selective queries rather than loading the
entire Parquet file into pandas.

The following example uses the canonical v1 dataset available through the shared, read-only dataset
directory:

```python
import duckdb
from pathlib import Path

parquet = Path(
    "/lab/datasets/orbital/"
    "space_track_tle_2025_canonical_v1/"
    "observations.parquet"
)

con = duckdb.connect()

# Display the dataset schema.
print(
    con.execute(
        "DESCRIBE SELECT * FROM read_parquet(?)",
        [str(parquet)],
    ).df().to_string(index=False)
)

# Retrieve the history of one satellite.
history = con.execute(
    """
    SELECT
        epoch_utc,
        mean_motion_rev_day,
        eccentricity,
        inclination_deg,
        bstar,
        source_records_at_epoch
    FROM read_parquet(?)
    WHERE norad_id = ?
      AND orbital_parse_ok
    ORDER BY epoch_utc
    """,
    [str(parquet), 53714],
).df()

print(f"Observations: {len(history):,}")
display(history.head())
```

To visualize mean motion:

```python
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(12, 4))

ax.plot(
    history["epoch_utc"],
    history["mean_motion_rev_day"],
    linewidth=0.8,
)

ax.set_title("NORAD 53714: Mean Motion During 2025")
ax.set_xlabel("TLE Epoch")
ax.set_ylabel("Mean Motion (rev/day)")
ax.grid(alpha=0.3)

plt.show()
```

These queries are read-only. The data will remain in its original location.

## 6. Important Findings from the Orbital Audit

The full analysis is documented in [2025 TLE Dataset Audit](tle-2025-audit.md).

Key findings:

| Finding | Result |
| --- | ---: |
| Source TLE pairs | 20,779,601 |
| Unique raw TLE pairs | 20,779,601 |
| Exact satellite/epoch combinations | 17,644,640 |
| Excess records at repeated epochs | 3,134,961 |
| Repeated-epoch groups with large mean-motion disagreements (>=0.001 rev/day) | 94 |
| Median gap between distinct epochs | 9.799 hours |
| Positive gaps under one second | 848,457 |
| Satellites meeting preliminary coverage criteria | 19,913 |

Interpretation:

- Different raw TLE text does not necessarily indicate a different orbital state.
- Repeated satellite/epoch records should not automatically be treated as independent observations.
- Distinct timestamps less than one second apart may also represent highly correlated records.
- Source-pair ordering and element-set number do not establish publication chronology.
- The preliminary eligible-satellite population is not a finalized ML training cohort.

## 7. Initial Forecasting Findings

An exploratory pilot used June 1–7, 2025 as the input period and searched for future observations
approximately 24 hours later.

The primary proposed matching tolerance is +/-1 hour.

A pilot with at most one input per satellite per UTC hour produced:

| Metric | Result |
| --- | ---: |
| Input observations | 316,907 |
| Matched future targets | 115,941 |
| Target availability | 36.59% |
| Mean timing deviation from 24 hours | 22.12 minutes |
| Persistence MAE | 0.00078038 rev/day |
| Persistence RMSE | 0.00422713 rev/day |
| Median absolute change | 0.00005452 rev/day |

The persistence baseline predicts that mean motion remains unchanged.

These are **exploratory pilot results**, not independently evaluated final-model results.

### Earlier full-year validation experiments

The full-year orbital forecasting population has now been constructed and evaluated.

The validation-selected orbital-only XGBoost configuration achieved a validation MAE of
approximately 0.00036710 rev/day.

Subsequent controlled raw-weather experiments produced:

| Configuration | Validation MAE (rev/day) |
| --- | ---: |
| Persistence | 0.000832 |
| M0: Orbital only | 0.00036710 |
| M1 v1: Historical weather alignment | 0.00042104 |
| M1 v2: Cadence-aware weather alignment | 0.00038437 |

Correcting environmental measurement timing reduced M1 validation MAE by 8.71% relative to the
historical configuration.

In this validation comparison, the corrected raw-weather model had 4.70% higher MAE than the
orbital-only baseline. See [notebook 03](../Notebooks/03_xgboost_weather_comparison.ipynb) for the
historical comparison and [notebook 05](../Notebooks/05_xgboost_clustering_comparison.ipynb) for
final M0–M5 test results.

## 8. Working with OMNI2 and TLE Together

The 2025 orbital and environmental datasets cover overlapping calendar periods, making retrospective
time-aligned analysis possible.

The reference environmental alignment policy is `completed_intervals_v2`.

For subsequent forecasting experiments:

- Use `forecast_pairs_2025_v1` as the authoritative orbital prediction population.
- Use `weather_states_2025_v2` as the authoritative derived environmental representation.
- Use `forecast_weather_2025_v2` for the integrated forecasting population.
- Match environmental states to forecasting origins using UTC input-hour boundaries.
- Join clustering features using `weather_state_id`.
- Preserve source-row identities and measurement interval provenance.
- Preserve missing raw-weather predictors.
- Fit environmental preprocessing and clustering models using training states only.
- Generate subsequent cluster features using frozen fitted transformations and centers.
- Do not exclude different sets of forecast pairs for different model configurations.

Clustering should operate on unique environmental states rather than millions of duplicated
environmental measurements associated with individual satellites.

The original preceding-hour weather representation is retained only for historical comparisons.

**Important limitation:** Neither TLE epoch timestamps nor historical OMNI2 measurement timestamps
establish when their data became operationally available.

The corrected alignment eliminates identified nominal measurement-time look-ahead, but does not
establish historical operational availability.

The experiments should therefore be described as retrospective epoch-aligned forecasting, not
demonstrated real-time operational forecasting.

## 9. Suggested Exploratory Tasks

Useful independent investigations include:

1. **Orbital coverage:** Compare the numbers and temporal distributions of TLE observations among
   satellites.
2. **Mean-motion changes:** Visualize short-term changes, outliers, and their differences across
   satellites.
3. **Environmental relationships:** Explore whether orbital changes appear associated with
   historical geomagnetic activity, while distinguishing correlation from causal evidence.
4. **Environmental regimes:** Continue K-Means and Fuzzy C-Means analysis using OMNI2, and
   investigate how the resulting clusters might be used in later forecasting experiments.

These investigations are exploratory and should not use held-out forecasting test data to select
modeling parameters.

## 10. Collaboration and Reproducibility

- Keep original and canonical datasets unchanged.
- Store notebooks and scripts in the Git repository on a feature branch.
- Store large generated results under `/lab/results`.
- Store fitted models under `/lab/models`.
- Record dataset versions, query criteria, selected features, random seeds, and any filtering rules.
- Do not commit raw or derived TLE Parquet datasets to GitHub.
- Cite Space-Track/USSPACECOM and NASA OMNI2 appropriately, and confirm applicable source-data
  sharing terms before redistributing data.
- Coordinate shared output schemas and train/test boundaries before final integration.

See [Data Strategy](data-strategy.md), [Clustering Onboarding](clustering-onboarding.md), and
[GitHub Development Guide](github-workflow.md) for the broader workflow.

**The immediate goal is to enable independent, reproducible exploration of the 2025 orbital and
weather datasets while the forecasting pipeline is developed.**
