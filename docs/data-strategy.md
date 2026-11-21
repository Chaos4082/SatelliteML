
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

The 2025 OMNI2 observations do not overlap orbital records collected in 2026, but they do overlap
the independently exported 2025 Space-Track GP-history dataset. This provides a suitable historical
period for investigating controlled, retrospective time-aligned fusion. Neither TLE epochs nor OMNI2
measurement timestamps establish operational publication times.

The [2025 TLE Dataset Audit](tle-2025-audit.md) documents the validated 20.78-million-record orbital
dataset, repeated-epoch behavior, mean-motion disagreements, temporal coverage, and initial
satellite eligibility criteria. Canonicalization and forecasting sample construction remain pending.

Higher-resolution OMNI products may be investigated separately. The hourly dataset remains the
initial clustering baseline.

### Initial Validation

- [ ] Measure repeated orbital epochs and fused snapshots per satellite.
- [ ] Examine the age and temporal alignment of orbital and weather measurements.
- [ ] Identify missing, invalid, and potentially stale features across the broader datasets.
- [ ] Review orbital source-selection and freshness logic.
- [ ] Determine suitable observation units and sampling intervals.
- [ ] Establish appropriate time-aware or satellite-grouped evaluation splits.
- [x] Validate the initial 2025 OMNI2 Parquet dataset and its missing-value statistics.

## ML Evaluation

Clustering experiments will compare K-Means and Fuzzy C-Means using relevant cluster-validity
measures, feature distributions, interpretability, and stability analysis.

XGBoost will predict mean motion from a later, distinct published orbital solution. A persistence
baseline and an orbital-only model will be compared against models incorporating raw weather,
K-Means assignments, and Fuzzy C-Means memberships.

The denoising autoencoder will require a suitable reconstruction or downstream evaluation objective
and remains supplementary to the primary model comparisons.

Feature selection, scaling, imputation, sampling, and validation procedures should be documented for
reproducibility. Preprocessing and clustering models must be fitted using training-period data only,
with chronological separation of training, validation, and test observations.

## Current Recommendation

Preserve the existing fusion pipeline and its historical data. Use independent environmental
clustering and an orbital-only forecasting baseline, then evaluate whether raw weather and
cluster-derived features provide useful additional predictive information.

**Open question:** Does the existing fusion strategy improve ML performance for the chosen research
tasks, or introduce sampling biases that require alternative preprocessing?

*The initial 2025 OMNI2 dataset has been validated. Broader database distributions, temporal
alignment, and fusion behavior still require empirical evaluation.*
