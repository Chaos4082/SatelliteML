
# Space-Track 2025 TLE Dataset: Validation and Exploratory Audit

## Purpose and Status

This document records the provenance, validation results, quality exceptions, repetition patterns,
and temporal characteristics of the 2025 Space-Track GP-history TLE dataset.

The dataset supports the SatelliteML investigation of whether historical space-weather measurements
improve prediction of future satellite mean motion.

**Status:** Source export, independent source integrity audit, exploratory coverage analysis,
canonical dataset v1 generation, and initial forecasting-pair construction are complete.

The orbital-only full-year XGBoost baseline has been evaluated. Independent canonical dataset
verification, selected regression tests, source-quality investigations, and later model comparisons
remain in progress.

All original-source measurements below describe the published `space_track_tle_2025_v1` Parquet
dataset unless otherwise noted. Published v1 artifacts are retained without retroactive
modification.

## 1. Source and Provenance

| Property | Value |
| --- | --- |
| Provider | Space-Track |
| Source | Annual GP-history 2LE ZIP |
| Archive | `2025.zip` |
| ZIP member | `data/exports/tle2025.txt` |
| Source records | 20,779,601 TLE pairs |
| Dataset version | `space_track_tle_2025_v1` |
| Format | Apache Parquet, Zstandard compression |
| Exporter | `scripts/export_tle.py` |
| Exported at (UTC) | 2026-11-21 00:11:14 |
| Publication timestamps | Unknown |

The exporter directly streams the ZIP member, validates both source checksums, parses and preserves
fixed-width TLE pairs, and writes versioned Parquet with a provenance manifest.

The original line 1 and line 2 text is retained for every record, including records whose orbital
fields cannot be fully parsed.

### File sizes and fingerprints

| Artifact | Size (bytes) |
| --- | ---: |
| Source ZIP | 1,135,214,274 |
| Uncompressed ZIP member | 2,909,072,588 |
| Published Parquet | 2,588,550,593 |

**Source ZIP SHA-256:**

`538650df61be2eb963ea255fb4074248ea79fe022846b0efb408fab6378d2983`

**Source member SHA-256:**

`54af216ca464e004eb11313259c6a69d492a8e04266e8835f4a81ff9561a1c72`

**Published Parquet SHA-256:**

`2ce050e80726f5c8c5252a036b97ad12a4f64d2621d4c7793143cce4d18d950c`

**Exporter script SHA-256 recorded in the v1 manifest:**

`df27692a3187270ac232279fff3b58c220e95412fa9dd07446029fa9dc31d5e0`

The script hash is specific to the original export. Subsequent exporter fixes do not retroactively
change the v1 Parquet or manifest.

### Dataset location

Host:

`/srv/satelliteml/datasets/orbital/space_track_tle_2025_v1/`

JupyterLab:

`/lab/datasets/orbital/space_track_tle_2025_v1/`

Files:

- `observations.parquet`
- `manifest.json`

The original published dataset should remain immutable.

## 2. Independent Integrity Verification

The completed export was independently checked using DuckDB, Parquet file hashing, and comparison
with the earlier source scan.

| Validation | Result |
| --- | --- |
| Source ZIP SHA-256 | Match |
| Source member SHA-256 | Match |
| Parquet SHA-256 | Match |
| Exported rows | 20,779,601 |
| Unique source-pair numbers | 20,779,601 |
| Source-pair range | 1 through 20,779,601 |
| Distinct NORAD IDs | 31,711 |
| Missing or out-of-year epochs | 0 |
| Non-null availability timestamps | 0 |

All independent audit assertions passed.

### Temporal extent

- Earliest epoch: `2025-01-01T00:00:00.999648+00:00`
- Latest epoch: `2025-12-31T22:22:20.946432+00:00`
- All 20,779,601 records have epochs in 2025.

An orbital epoch represents the reference time of the TLE orbital elements. It is **not** a verified
source publication or availability timestamp.

Accordingly, `available_at_utc` is null for all records.

## 3. Checksum and Orbital Quality

### TLE checksum results

| Status | TLE lines |
| --- | ---: |
| Valid checksum | 41,487,646 |
| Missing checksum | 71,552 |
| Mismatched checksum | 4 |
| Total lines | 41,559,202 |

These counts match the independent scan of the source data.

Records with missing or mismatched checksums were retained and flagged, rather than discarded.

### Orbital validation exceptions

The original v1 manifest reports:

- 2 orbital parse failures.
- 20 physical-range warnings.

All 22 exceptions were investigated.

#### Two BSTAR parsing failures

| NORAD ID | Pair number | BSTAR text |
| --- | ---: | --- |
| 58435 | 13,363,087 | `49000-10` |
| 53577 | 19,293,162 | `87000-10` |

Both records have matching TLE checksums, but their BSTAR fields do not conform to the exporter's
standard single-digit exponent parser.

A two-digit negative exponent interpretation is plausible, but unverified. No numerical replacement
is assumed.

The v1 exporter leaves all parsed orbital numeric fields null when a field-level parsing exception
occurs. The original TLE text remains available for recovery or reprocessing.

**Disposition:** Retain the original records. Do not silently infer corrected BSTAR values.

#### Twenty angular-range warnings

All 20 warnings arise from a value of exactly 360.0 degrees:

| Field | Count |
| --- | ---: |
| Right ascension of ascending node (RAAN) | 1 |
| Mean anomaly | 19 |

An angle of 360 degrees is equivalent to zero degrees. The original exporter's range check excluded
the upper endpoint, causing these warnings.

The exporter has subsequently been targeted for a validation correction. The existing v1 manifest
nevertheless records the original 20 warnings.

These warnings are not evidence of physically impossible orbits. They are also not a substitute for
full orbital propagation validation.

## 4. Satellite Coverage

The archive contains 31,711 distinct NORAD catalog IDs.

### Source-record coverage

| Measurement | Value |
| --- | ---: |
| Total source observations | 20,779,601 |
| Minimum observations per satellite | 1 |
| Maximum observations per satellite | 1,617 |
| Average observations per satellite | 655.3 |
| Median observations per satellite | 757 |
| Satellites with >=100 observations | 30,001 |
| Satellites with >=500 observations | 21,450 |
| Satellites with >=1,000 observations | 1,738 |
| Satellites spanning >=180 days | 27,783 |

Observation-count distribution:

| Records per satellite | Satellites | Source observations |
| --- | ---: | ---: |
| 1–9 | 283 | 1,075 |
| 10–49 | 453 | 13,447 |
| 50–99 | 974 | 71,582 |
| 100–499 | 8,551 | 2,468,018 |
| 500–999 | 19,712 | 15,930,624 |
| 1,000+ | 1,738 | 2,294,855 |

These counts include records sharing a satellite and epoch. They therefore overstate the number of
distinct temporal keys.

## 5. Repeated-Epoch Analysis

### Raw duplication versus shared epochs

| Measurement | Count |
| --- | ---: |
| Source TLE pairs | 20,779,601 |
| Distinct raw line1/line2 pairs | 20,779,601 |
| Exact raw-pair duplicates | 0 |
| Distinct satellite/epoch keys | 17,644,640 |
| Repeated satellite/epoch groups | 3,125,702 |
| Excess occurrences at shared epochs | 3,134,961 |
| Maximum occurrences for one satellite/epoch | 59 |

Every original raw TLE pair is unique.

However, multiple distinct TLE records frequently refer to the same NORAD ID and exact epoch.

The excess same-epoch occurrences constitute approximately 15.09% of all source records.

**Important:** "Unique raw TLE" does not mean "independent orbital observation."

### Differences within repeated-epoch groups

Repeated groups were classified by comparing fixed-width textual fields, not by performing orbit
propagation.

| Category | Groups | Excess occurrences |
| --- | ---: | ---: |
| Same orbital and selected dynamic fields | 2,782,126 | 2,787,030 |
| Different selected dynamic fields only | 241,336 | 242,504 |
| Different orbital fields | 102,240 | 105,427 |
| **Total** | **3,125,702** | **3,134,961** |

Shares of excess occurrences:

- Same orbital and dynamic fields: 88.90%.
- Different selected dynamic fields: 7.74%.
- Different orbital fields: 3.36%.

Approximately 96.64% of excess occurrences are in groups whose six primary orbital fields have
identical text.

The classifications compare selected field spans. They do not establish numerical or physical
equivalence under SGP4.

### Differences outside the compared orbital fields

Within the 2,782,126 groups with matching orbital and selected dynamic fields:

| Differing content | Groups |
| --- | ---: |
| Element-set number | 2,782,126 |
| Revolution number | 1,654,301 |
| Classification/designator | 138 |
| Checksum character(s) | 2,656,826 |

These counts overlap.

Every group in this category differs in element-set number, suggesting repeated or revised
element-set records with matching primary orbital fields.

Element-set number is not treated as a verified publication timestamp or a universally reliable
ordering of revisions.

Checksum-character differences can result from changes to other TLE characters and do not
necessarily indicate an additional orbital difference.

## 6. Same-Epoch Mean-Motion Disagreements

The 102,240 groups with differing primary orbital fields were further examined for differences in
mean motion.

For each group, the difference was calculated as:

`max(mean_motion_rev_day) - min(mean_motion_rev_day)`

| Mean-motion difference (rev/day) | Groups | Excess records |
| --- | ---: | ---: |
| Exactly identical | 67,326 | 68,231 |
| Greater than 0, below 0.000001 | 31,629 | 32,523 |
| 0.000001 to below 0.00001 | 1,209 | 1,685 |
| 0.00001 to below 0.0001 | 1,640 | 2,394 |
| 0.0001 to below 0.001 | 342 | 466 |
| 0.001 or greater | 94 | 128 |
| **Total** | **102,240** | **105,427** |

Key findings:

- 65.85% of these groups have identical mean motion.
- 96.79% have identical mean motion or a difference below 0.000001 rev/day.
- Only 94 groups differ by at least 0.001 rev/day.

These thresholds are descriptive, not validated physical significance thresholds.

In particular, even a difference below 0.000001 rev/day may matter if the intended prediction target
is a very small change in mean motion.

The 94 larger disagreements should be retained as identifiable quality cases during downstream
sensitivity analysis.

## 7. Temporal Spacing

Repeated exact satellite/epoch keys were excluded before calculating consecutive temporal gaps.

Distinct satellite/epoch keys: **17,644,640**.

Consecutive intervals: **17,612,929**.

### Overall interval statistics

| Statistic | Hours |
| --- | ---: |
| Average | 13.722 |
| Median | 9.799 |
| 90th percentile | 24.060 |
| 95th percentile | 32.741 |
| 99th percentile | 79.686 |
| Maximum | 7,025.683 |

The minimum interval was displayed as zero after rounding, but the distinct-epoch analysis did not
include exact duplicate satellite/epoch keys.

### Gap distribution

| Gap interval | Count |
| --- | ---: |
| Up to 1 hour | 867,610 |
| Above 1, up to 6 hours | 3,503,796 |
| Above 6, up to 12 hours | 5,969,943 |
| Above 12, up to 24 hours | 5,519,390 |
| Above 24, up to 72 hours | 1,546,748 |
| Above 72 hours | 205,442 |

Approximately 90.05% of consecutive distinct-epoch intervals are no longer than 24 hours.

### Subsecond intervals

**848,457 intervals are greater than zero but shorter than one second**, representing approximately
4.82% of all consecutive intervals.

These records have distinct epoch timestamps and should not be mistaken for exact timestamp
duplicates.

Their frequency suggests that the temporal-key definition may still represent multiple
near-coincident orbital records.

Possible explanations include small epoch revisions, numerical adjustments, or other
source-generation behavior. The cause has not been established.

No automatic merging of subsecond records has been performed.

A future sensitivity analysis should evaluate whether near-coincident epochs inflate apparent
observation density or affect forecasting-sample eligibility.

## 8. Per-Satellite Temporal Eligibility

The per-satellite audit measured unique epochs, first-to-last coverage, and the proportion of
consecutive intervals at most 24 hours long.

| Criterion | Satellites |
| --- | ---: |
| At least 100 distinct epochs | 29,351 |
| At least 500 distinct epochs | 19,328 |
| Span of at least 180 days | 27,783 |
| At least 80% of gaps no longer than 24 hours | 23,237 |
| All three initial candidate criteria | 19,913 |

The median of per-satellite median gaps is approximately 10.83 hours.

### Preliminary candidate population

An initial exploratory screening rule identifies satellites meeting all of the following:

1. At least 100 distinct epoch timestamps.
2. First-to-last epoch span of at least 180 days.
3. At least 80% of consecutive gaps within 24 hours.

**Result: 19,913 satellites (62.8% of NORAD IDs).**

This is not yet a final training population.

In particular, the 848,457 subsecond intervals count toward the short-gap criterion. Eligibility may
change after near-coincident observation behavior is better understood.

The selection may also favor frequently tracked objects. Any resulting population bias must be
documented.

## 9. Implications for ML Design

### Canonical observation unit

The raw TLE pair is the archival unit, but a different observation unit is needed for supervised
forecasting.

The initial canonicalization proposal is one representative per exact `(norad_id, epoch_utc)` key.

Proposed deterministic selection priority:

1. Successfully parsed orbital fields.
2. Valid checksum status.
3. Lowest source-pair number as a final tie-breaker.

This is a reproducibility rule, not a claim that the selected record is the first published, newest,
or most accurate.

Derived data should retain provenance, the number of source records per epoch, and within-group
target disagreement.

Near-coincident but distinct epochs should remain distinguishable until a separate policy has been
evaluated.

### Canonical Dataset v1: Implementation Results

The first canonical dataset was successfully generated on November 21, 2026 (UTC).

- **Version:** `space_track_tle_2025_canonical_v1`
- **Source:** `space_track_tle_2025_v1`
- **Canonical observations:** 17,644,640
- **NORAD catalog IDs retained:** 31,711
- **Excess source occurrences consolidated:** 3,134,961
- **Groups with mean-motion disagreement >=0.001 rev/day:** 94
- **Selected records with unresolved orbital parsing:** 2

The transformation selects one representative for each exact `(norad_id, epoch_utc)` combination.
Selection prioritizes successful orbital parsing, valid checksums, and finally the lowest
source-pair number.

The source-pair number is a deterministic tie-breaker, not evidence of publication chronology or
orbital accuracy.

The derived dataset retains source multiplicity and mean-motion spread statistics. Distinct
timestamps separated by less than one second were not consolidated.

**Canonical Parquet SHA-256:**

`c21184cc8c1baa6e7ca512f57f865bba41d59be9bf6d8865d440cdf18c109ddc`

The original source Parquet remains unchanged.

Canonicalization has completed its internal consistency checks. Independent validation and ML
sampling evaluation are separate steps.

### Proposed prediction task

Primary research target:

Future satellite mean motion, possibly expressed as change relative to the input observation's mean
motion.

Candidate forecasting horizon:

- Approximately 24 hours ahead.
- A preliminary target-matching tolerance of +/-1 hour.
- Secondary experiments may examine 6-hour and 72-hour horizons.

A June 1–7, 2025 pilot measured 24-hour target availability using several tolerances. The +/-1-hour
window matched 36.63% of eligible raw inputs, while the hourly-thinned persistence pilot matched
36.59%.

These results support using +/-1 hour as the initial proposed tolerance, subject to full-year
evaluation and sensitivity analysis. The exact prediction interval should be retained for every
generated sample.

A prediction at a specified horizon must not be defined merely as "the next available TLE."

### Baselines and experimental comparisons

The proposed comparison is:

1. Persistence: predict unchanged mean motion.
2. Orbital-only ML model.
3. Orbital features plus historical OMNI2 measurements.
4. Potential additional models using environmental cluster assignments or fuzzy memberships.

All comparisons should use a consistent eligible population, target definition, and evaluation
split.

A model should not receive fields from the future target TLE as input features.

### Temporal splitting and leakage

Use chronological training, validation, and test partitions.

Input observations and their future targets must be assigned without crossing evaluation boundaries
improperly.

Preprocessing, scaling, imputation, clustering, and learned transformations must be fitted using
training-period data only.

Satellite identity and correlated orbital histories may also affect generalization estimates.

### Source availability limitation

The TLE epoch is not a verified time of publication or operational availability.

The 2025 NASA OMNI2 dataset also uses retrospective measurement timestamps; its operational
publication times have not been established.

Therefore, results using these sources should be described as **retrospective epoch-aligned
forecasting experiments**.

They must not be presented as proven real-time forecasting performance without additional
availability evidence.

### Initial 24-Hour Persistence Benchmark

A pilot using June 1–7, 2025 input observations evaluated a 24-hour prediction horizon with a
+/-1-hour target tolerance.

After selecting at most one input observation per satellite per UTC hour:

| Metric | Result |
| --- | ---: |
| Eligible hourly-thinned inputs | 316,907 |
| Matched prediction pairs | 115,941 |
| Target availability | 36.59% |
| Distinct target records | 114,717 |
| Mean target timing error | 22.12 minutes |
| Persistence MAE | 0.00078038 rev/day |
| Persistence RMSE | 0.00422713 rev/day |
| Median absolute change | 0.00005452 rev/day |

The persistence model assumes unchanged mean motion between input and target epochs.

RMSE substantially exceeds MAE, indicating that larger prediction errors have a strong influence on
aggregate performance.

These measurements are exploratory pilot results, not held-out test-set results.

Future ML experiments must use identical target-matching and evaluation populations when comparing
persistence, orbital-only models, and models incorporating space weather.

## 10. Decisions and Outstanding Work

### Completed

- [x] Recover and identify the original 2025 Space-Track ZIP.
- [x] Independently verify source checksums.
- [x] Stream and export all TLE pairs into versioned Parquet.
- [x] Independently verify Parquet integrity and counts.
- [x] Investigate checksum and orbital parsing anomalies.
- [x] Measure exact raw duplication and epoch collisions.
- [x] Classify same-epoch field differences.
- [x] Quantify same-epoch mean-motion disagreements.
- [x] Measure overall temporal gaps.
- [x] Assess preliminary per-satellite temporal coverage.
- [x] Implement deterministic one-record-per-satellite/epoch canonicalization.
- [x] Generate canonical v1 and verify its internal row and collision counts.
- [x] Measure 24-hour target-matching rates across several tolerances.
- [x] Establish an exploratory, hourly-thinned 24-hour persistence benchmark.
- [x] Verify original and canonical TLE dataset readability from the collaborator's JupyterLab
  container.

### Remaining

- [ ] Complete independent canonical Parquet verification.
- [ ] Add regression tests for canonical representative selection and near-coincident epochs.
- [ ] Add regression tests for the updated 360-degree angular-range validation.
- [ ] Determine whether a revised source dataset version is warranted.
- [ ] Investigate the 94 larger same-epoch mean-motion disagreements.
- [ ] Characterize subsecond and near-coincident observations.
- [ ] Reevaluate satellite eligibility after applying final sampling rules.
- [ ] Implement versioned forecasting sample generation.
- [ ] Establish chronological training, validation, and test partitions.
- [ ] Train and evaluate an orbital-only forecasting baseline.
- [ ] Integrate historical OMNI2 data with explicit temporal alignment.
- [ ] Evaluate raw weather and environmental clustering features.

## 11. Reproducibility Notes

All audit calculations were performed on the published v1 Parquet using Python and DuckDB in the
SatelliteML Jupyter container.

The principal aggregation units were:

- Source TLE pair.
- NORAD catalog ID.
- Exact `(norad_id, epoch_utc)` key.
- Consecutive distinct epochs within a NORAD ID.

Exact raw-pair duplication was checked using `(line1, line2)`.

Field comparisons within repeated-epoch groups used fixed-width source substrings. Mean-motion
disagreement used parsed numeric values.

Temporal intervals were computed between sorted distinct microsecond-resolution epochs within each
NORAD ID.

Approximate quantiles were used for gap-percentile summaries.

The complete original Parquet and manifest are the authoritative input artifacts for reproducing
these measurements.

The data in this document must not be silently reinterpreted as results from a later exporter or
canonical dataset version.

## 12. Summary

The 2025 Space-Track archive contains 20.78 million unique raw TLE pairs from 31,711 NORAD catalog
IDs.

Independent verification confirms that the source records were preserved and the published Parquet
matches its provenance manifest.

Approximately 3.13 million source occurrences repeat a satellite/epoch key, but most have matching
primary orbital fields. Differences in mean motion are generally small.

Temporal coverage is promising: the median distinct-epoch interval is 9.799 hours, and 19,913
satellites meet the initial exploratory screening criteria.

However, near-coincident timestamps, source availability uncertainty, and same-epoch version
selection must be handled before constructing defensible supervised-learning samples.

Canonical orbital dataset v1 has now been generated and made accessible to both contributors. The
next milestones are independent canonical validation and a versioned, leakage-aware forecasting
sample generator.
