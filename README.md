
# SatelliteML

Machine learning analysis of satellite situational awareness data for Wright State University's CS
7830 course.

**Authors:** Adrien Abbey and Dominic Mohrhardt

## Overview

This project investigates the use of machine learning to analyze satellite orbital characteristics
and space-weather data.

The primary research question is whether space-weather observations improve prediction of future
satellite mean motion, and whether unsupervised clustering of environmental conditions provides
additional predictive value.

Orbital and collected environmental data originate from
[WrightStateSatResearch](https://github.com/adrienabbey/WrightStateSatResearch), which collects and
combines satellite observations, orbital elements, and environmental measurements in MariaDB.
Historical NASA OMNI2 files are also used directly to produce reproducible environmental datasets.

### Planned Models

| Model | Primary Responsibility |
| --- | --- |
| K-Means | Dominic — environmental clustering |
| Fuzzy C-Means | Dominic — environmental clustering |
| XGBoost | Adrien — orbital forecasting and integration |
| Denoising Autoencoder | Joint — supplementary experiment |

The main evaluation will compare an orbital-only baseline against models incorporating raw weather
measurements, K-Means assignments, and Fuzzy C-Means memberships.

**Final report:** December 7, 2026.

## Data Strategy

We plan to investigate three dataset representations:

1. **Orbital-only:** Satellite orbital characteristics without environmental features.
2. **Existing fused:** Records from `canonical_fused_ml_entry`.
3. **Time-aligned fusion:** Orbital and space-weather features aligned using an explicitly defined
   sampling strategy.

Environmental observations will also be clustered independently, with derived clustering features
joined to eligible orbital prediction samples.

The goal is to determine which representations are appropriate for each ML task, rather than
assuming the existing fused dataset is optimal.

The first validated environmental dataset contains 8,760 hourly NASA OMNI2 observations from 2025,
including 8,687 observations with all eight selected weather features present.

The 2025 Space-Track GP-history dataset has also been exported and independently validated:
20,779,601 TLE pairs covering 31,711 NORAD catalog IDs. Subsequent analysis identified 17,644,640
distinct satellite/epoch combinations, substantial same-epoch repetition, and 19,913 satellites
meeting preliminary temporal-coverage criteria.

See the [2025 TLE Dataset Audit](docs/tle-2025-audit.md) for provenance, validation results,
temporal coverage, data-quality findings, and implications for ML preprocessing.

See [Data Strategy](docs/data-strategy.md) for details.

## Development Environment

Current infrastructure:

- **Compute:** AMD Ryzen AI Max+ 395, 128 GB RAM, Radeon 8060S
- **Platform:** Ubuntu Server, Docker Compose
- **Development:** Python 3.14, JupyterLab
- **Libraries:** PyArrow, DuckDB, scikit-learn, scikit-fuzzy, XGBoost
- **Data:** MariaDB, historical NASA OMNI2 and Space-Track TLE archives, and versioned Parquet
  datasets

The JupyterLab environment runs in a separate Docker Compose project. Historical OMNI2 files are
converted directly to Parquet using `scripts/export_omni2.py`, while database-derived exports will
use read-only access to the research databases.

Large datasets, local workspaces, and database credentials remain outside Git.

## Project Planning

- [2025 Dataset Guide](docs/2025-datasets-guide.md) — Current dataset status, shared access, orbital
  and environmental schemas, example DuckDB queries, and exploratory research ideas.
- [Research Plan](docs/research-plan.md) — Research objectives, experimental methodology, and
  proposed project scope.
- [Implementation Plan](docs/implementation-plan.md) — Infrastructure, dataset interfaces,
  development responsibilities, and milestones.
- [Clustering Onboarding](docs/clustering-onboarding.md) — Environment access, environmental
  dataset, and initial K-Means/FCM deliverables for the clustering workstream.
- [GitHub Development Guide](docs/github-workflow.md) — First-time GitHub setup, SSH authentication,
  development branches, and pull requests for JupyterLab contributors.
- [Clustering Integration Review](docs/clustering-integration-review.md) — Required methodological
  changes and recommendations for integrating environmental clustering into forecasting.
- [Analysis and Paper Planning Notes](docs/analysis-and-paper-planning-notes.md) — Experimental
  findings, methodological decisions, research limitations, and remaining analyses.

The research and implementation plans remain working documents subject to team review and revision.

## Status

**The controlled M0–M5 forecasting comparison is complete.** Orbital-only XGBoost had the lowest
test MAE. K-means and fuzzy C-means features modestly improved the raw-weather model on the
November–December 2025 test partition.

See the [final comparison notebook](Notebooks/05_xgboost_clustering_comparison.ipynb) for the test
results and sensitivity checks.

Completed:

- [x] Establish contributor-specific JupyterLab environments.
- [x] Export and independently validate the 2025 NASA OMNI2 dataset.
- [x] Export and independently validate 20,779,601 historical TLE records.
- [x] Investigate TLE quality exceptions and temporal coverage.
- [x] Generate canonical TLE v1 with 17,644,640 satellite/epoch observations.
- [x] Establish a reproducible 24-hour forecasting-pair dataset.
- [x] Implement chronological training, validation, and test partitions.
- [x] Train and evaluate the orbital-only XGBoost baseline.
- [x] Audit environmental measurement timing and identify temporal look-ahead.
- [x] Construct and validate cadence-aware environmental states.
- [x] Integrate corrected environmental features with all 6,843,349 forecast pairs.
- [x] Complete the controlled M0–M1 validation comparison.
- [x] Publish the cadence-aware environmental dataset and verify access from both contributors'
  JupyterLab environments.
- [x] Adapt K-Means and Fuzzy C-Means to the corrected environmental representation.
- [x] Finalize the clustering-feature export contract.
- [x] Evaluate the M2–M5 forecasting configurations.
- [x] Conduct the final controlled M0–M5 test comparison.

Next steps:

- [ ] Complete independent canonical dataset verification.
- [ ] Complete the supplementary experiment and final report.

**Final report:** December 7, 2026.

See the [2025 Dataset Guide](docs/2025-datasets-guide.md) for dataset locations and the [Analysis
and Paper Planning Notes](docs/analysis-and-paper-planning-notes.md) for experimental findings and
methodological decisions.

## Related Project

[WrightStateSatResearch](https://github.com/adrienabbey/WrightStateSatResearch) — Source data
collection, normalization, and fusion infrastructure.
