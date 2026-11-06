# Data Strategy and Fusion Evaluation

## Background

The [WrightStateSatResearch](https://github.com/Chaos4082/WrightStateSatResearch) project collects
orbital data from CelesTrak and Space-Track, along with space-weather observations from NOAA SWPC.

Its fusion pipeline combines these sources into `canonical_fused_ml_entry`.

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

### Initial Validation

- [ ] Measure repeated orbital epochs and fused snapshots per satellite.
- [ ] Examine the age and temporal alignment of orbital and weather measurements.
- [ ] Identify missing, invalid, and potentially stale features.
- [ ] Review orbital source-selection and freshness logic.
- [ ] Determine suitable observation units and sampling intervals.
- [ ] Establish appropriate time-aware or satellite-grouped evaluation splits.

## ML Evaluation

Clustering experiments will compare K-Means, Fuzzy C-Means, and BIRCH using relevant
cluster-validity measures and stability analysis.

XGBoost requires a defined prediction target. The denoising autoencoder will require a suitable
reconstruction or downstream evaluation objective.

Feature selection, scaling, sampling, and validation procedures should be documented for
reproducibility.

## Current Recommendation

Preserve the existing fusion pipeline and its historical data. Begin with an orbital-only baseline,
then evaluate whether fusion provides useful additional information.

**Open question:** Does the existing fusion strategy improve ML performance for the chosen research
tasks, or introduce sampling biases that require alternative preprocessing?

*These findings are based on static review of the supplied source code. Actual database
distributions and runtime behavior have not yet been validated.*
