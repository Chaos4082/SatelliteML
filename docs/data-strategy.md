
# Data Strategy and Fusion Evaluation

## Background

The [WrightStateSatResearch](https://github.com/adrienabbey/WrightStateSatResearch) project collects
orbital data from CelesTrak and Space-Track, along with space-weather observations from NOAA SWPC.

Its fusion pipeline combines these sources into `canonical_fused_ml_entry`.

Historical NASA OMNI2 files are also available as an independent environmental data source and can
be converted directly to Parquet without passing through MariaDB.

### Existing Fusion Behavior

Static source-code inspection indicates that the pipeline:

- Selects available orbital elements and propagates satellite positions using SGP4.
- Associates recent space-weather observations with each satellite.
- Generates timestamped satellite-state snapshots.
- Records provenance, age, and quality information.

Orbital data and space weather update at different frequencies. Consequently, multiple fused
snapshots may reuse the same underlying orbital elements.

This is not necessarily incorrect, but it affects how records should be interpreted during ML
training.

## Potential ML Concerns

| Concern | Implication |
| --- | --- |
| Repeated orbital elements | May disproportionately weight certain observations during clustering |
| Different source update frequencies | Can introduce inconsistent temporal relationships |
| Stale source measurements | May reduce feature relevance |
| Correlated snapshots | Can cause misleading evaluation results with random train/test splits |
| Current-state orbital tables | May lack historical records preserved by the fused dataset |

The existing fusion pipeline is useful for monitoring satellite states, but its suitability for each
ML task requires evaluation.

## Proposed Approach

Compare three dataset representations:

| Dataset | Description |
| --- | --- |
| Orbital-only | Distinct orbital observations and derived orbital features |
| Existing fused | Current canonical fused records |
| Time-aligned fused | Satellite observations combined with weather features using controlled temporal alignment |

Comparisons should use consistent observation populations and preprocessing wherever possible.

Environmental clustering will operate on unique, time-indexed weather observations rather than
duplicated satellite-weather combinations. Cluster-derived features will be stored separately and
joined to eligible orbital prediction samples.

### Initial Environmental Dataset: NASA OMNI2 (2025)

The first environmental dataset uses the hourly NASA OMNI2 file for 2025.

- **Source:** `omni2_2025.dat`
- **Source archive:** <https://cdaweb.gsfc.nasa.gov/pub/data/omni/low_res_omni/>
- **Source SHA-256:** `0c1cbad73ad812883a4c1ab49fbe30dda842d65efb89f5c0ea9f3447f9f52a5b`
- **Exporter:** `scripts/export_omni2.py`
- **Format:** Apache Parquet, compressed with Zstandard
- **Dataset version:** `omni2_2025_v1`
- **Output:** `/srv/satelliteml/datasets/environmental/omni2_2025_v1/`

The exporter runs in an isolated Docker container. It reads the original NASA file from
`/srv/satelliteml/sources/omni2/`, validates its SHA-256 checksum and hourly continuity, converts
NASA missing-value markers to nulls, and publishes a versioned Parquet dataset with a provenance
manifest.

The validated dataset contains 8,760 hourly observations, of which 8,687 have all eight selected
features present.

| Feature | Missing Observations |
| --- | ---: |
| `bt_nt` | 48 |
| `bz_gsm_nt` | 48 |
| `proton_density_cm3` | 61 |
| `solar_wind_speed_kms` | 61 |
| `kp` | 0 |
| `dst_nt` | 0 |
| `ap` | 0 |
| `f107_sfu` | 0 |

Independent inspection of the Parquet file confirmed its row count, checksum, missing-value counts,
and complete-row count against the exported manifest. These statistics also match the previously
inspected MariaDB import, although source-file checksum equivalence has not yet been confirmed.

To reproduce the export, place the matching source file in the configured source directory and run:

```bash
docker compose -f compose.lab.yaml run --rm --no-deps exporter \
  --year 2025 \
  --version omni2_2025_v1 \
  --expected-sha256 0c1cbad73ad812883a4c1ab49fbe30dda842d65efb89f5c0ea9f3447f9f52a5b
```

The exporter intentionally refuses to overwrite an existing dataset version. Reproduction requires a
fresh output location or an explicitly different version identifier.

The dataset preserves missing measurements without imputation. The `available_at_utc` field is null
because operational availability times are not established for these retrospective records.
Historical observations must not be assumed to have been available at their measurement timestamps.

The 2025 OMNI2 observations overlap the independently exported 2025 Space-Track GP-history dataset,
providing a common historical period for retrospective orbital-weather analysis.

The source orbital dataset (`space_track_tle_2025_v1`) contains 20,779,601 TLE pairs. A derived
canonical dataset (`space_track_tle_2025_canonical_v1`) has been generated with 17,644,640
observations, selecting one representative per exact satellite/epoch key.

The canonical dataset passed internal consistency checks and has been made accessible through the
shared dataset directory. Access from Dominic's JupyterLab container was confirmed for both the
original and canonical TLE datasets.

Independent verification of the canonical output, forecasting sample construction, and chronological
model evaluation remain outstanding.

The initial 24-hour target-matching pilot found a 36.59% match rate after hourly input thinning,
using a +/-1-hour matching tolerance. A preliminary persistence benchmark produced MAE of 0.00078038
rev/day and RMSE of 0.00422713 rev/day. These are exploratory results, not final held-out evaluation
metrics.

See the [2025 Dataset Guide](2025-datasets-guide.md) for collaborator access and examples, and the
[2025 TLE Dataset Audit](tle-2025-audit.md) for detailed data-quality and temporal findings.

Neither orbital epochs nor OMNI2 observation timestamps establish when the corresponding data became
operationally available. The current experiments must therefore be described as retrospective.

Higher-resolution OMNI products may be investigated separately. The hourly dataset remains the
initial clustering baseline.

### Initial Validation

- [x] Measure repeated orbital epochs per satellite in the 2025 Space-Track dataset.
- [ ] Measure repeated fused snapshots per satellite in the existing database.
- [ ] Examine the age and temporal alignment of orbital and weather measurements.
- [ ] Identify missing, invalid, and potentially stale features across the broader datasets.
- [ ] Review orbital source-selection and freshness logic.
- [ ] Determine suitable observation units and sampling intervals.
- [ ] Establish appropriate time-aware or satellite-grouped evaluation splits.
- [x] Validate the initial 2025 OMNI2 Parquet dataset and its missing-value statistics.

## ML Evaluation

Clustering experiments will compare K-Means and Fuzzy C-Means using relevant cluster-validity
measures, feature distributions, interpretability, and stability analysis.

XGBoost predicts the change in satellite mean motion between an eligible input TLE and a later,
distinct target TLE approximately 24 hours afterward.

The primary forecasting population contains 6,843,349 input/target pairs.

Publication and operational availability timestamps remain unknown, so the experiments constitute
retrospective epoch-aligned forecasting.

A persistence baseline and an orbital-only model are compared against models incorporating raw
weather, K-Means assignments, and Fuzzy C-Means memberships.

All subsequent environmental forecasting configurations use the corrected `completed_intervals_v2`
environmental alignment policy and a common forecasting population. The denoising autoencoder will
require a suitable reconstruction or downstream evaluation objective and remains supplementary to
the primary model comparisons.

Feature selection, scaling, imputation, sampling, and validation procedures should be documented for
reproducibility. Preprocessing and clustering models must be fitted using training-period data only,
with chronological separation of training, validation, and test observations.

## Current Recommendation

Preserve the existing fusion pipeline, original OMNI2 dataset, and historical orbital archives.

For the primary forecasting experiments, use the independently constructed orbital forecasting
population and the corrected cadence-aware environmental representation.

The reference environmental-state dataset is `weather_states_2025_v2`.

This representation addresses nominal timing inconsistencies caused by combining hourly,
three-hourly, and daily environmental measurements in a single hourly source record.

Both contributors have verified access to the corrected environmental dataset.

The controlled raw-weather comparison has been completed. Correcting environmental alignment
improved the weather-enhanced model relative to its historical configuration, but the orbital-only
baseline remains superior on validation MAE.

The next experiment will investigate whether K-Means and Fuzzy C-Means representations provide
useful additional predictive information.

Clustering should be performed on unique environmental states, with training-only fitting and frozen
transformations for subsequent chronological partitions.

The original fused dataset remains available for supplementary investigations but is not the
reference input for the primary M0–M5 forecasting comparison.

See the [2025 Dataset Guide](2025-datasets-guide.md) for implemented dataset locations and the
[Clustering Integration Review](clustering-integration-review.md) for the next integration stage.

**Open question:** Can environmental clustering provide incremental predictive value beyond the
established orbital-only and raw-weather forecasting configurations?
