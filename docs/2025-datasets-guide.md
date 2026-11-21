# SatelliteML — 2025 Dataset Guide

**For:** SatelliteML contributors  
**Updated:** November 21, 2026  
**Status:** Validated historical datasets available; forecasting preprocessing in development

## 1. Project Status

SatelliteML investigates whether space-weather measurements improve predictions of future satellite
mean motion, and whether environmental clustering adds useful predictive information.

We have completed the initial ingestion and validation of two historical datasets covering calendar
year 2025.

| Dataset | Rows | Purpose |
| --- | ---: | --- |
| NASA OMNI2 hourly weather | 8,760 | Environmental clustering and space-weather features |
| Space-Track TLE source | 20,779,601 | Complete historical orbital-element archive |
| Canonical TLE v1 | 17,644,640 | One representative per satellite and exact epoch |

The orbital archive contains 31,711 distinct NORAD catalog IDs.

The source TLE dataset passed an independent integrity audit. Canonical v1 was generated
successfully and passed its internal row-count and source-collision checks; independent output
verification remains pending.

**Current development milestone:** Construct reproducible forecasting samples, establish
chronological evaluation splits, and train an orbital-only baseline before integrating space-weather
features.

The datasets themselves are not stored in GitHub.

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

The `/lab/results` directories are **not shared between contributors**. The host mounts different
results directories into the two JupyterLab containers.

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

**Intended shared Parquet location:**

`/lab/datasets/orbital/space_track_tle_2025_canonical_v1/observations.parquet`

**Intended shared manifest location:**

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

The next forecasting implementation will produce versioned training samples, enforce chronological
evaluation boundaries, and train an orbital-only model. Environmental features will be added
afterward using the same evaluation population.

## 8. Working with OMNI2 and TLE Together

The 2025 orbital and environmental datasets cover overlapping calendar periods, making retrospective
time-aligned analysis possible.

For exploratory comparisons:

- Match records using UTC timestamps.
- Keep orbital epochs and weather observation times as separate fields.
- Record the age of the weather measurement used.
- Preserve missing weather values rather than silently replacing them with zero.
- Remember that Kp, ap, and F10.7 have different underlying measurement cadences.
- Do not use weather observations later than the orbital input epoch as predictors.

**Important limitation:** Neither TLE epoch timestamps nor historical OMNI2 measurement timestamps
establish when their data became operationally available.

Time-aligned analyses should therefore be described as retrospective, not demonstrated real-time
forecasting.

Clustering must be fitted only using its designated training period, and cluster-derived features
should remain separate from the original environmental dataset.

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
