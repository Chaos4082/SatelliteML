# SatelliteML

Machine learning analysis of satellite situational awareness data for Wright State University's CS
7830 course.

**Authors:** Adrien Abbey and Dominic Mohrhardt

## Overview

This project investigates the use of machine learning to analyze satellite orbital characteristics
and space-weather data.

The data originates from
[WrightStateSatResearch](https://github.com/Chaos4082/WrightStateSatResearch), which collects and
combines satellite observations, orbital elements, and environmental measurements in MariaDB.

### Planned Models

| Model | Responsible | Target Date |
| --- | --- | --- |
| K-Means | Adrien | Nov. 14 |
| Fuzzy C-Means | Adrien | Nov. 14 |
| BIRCH | Dominic | Nov. 14 |
| XGBoost | Dominic | Dec. 5 |
| Denoising Autoencoder | Adrien | Dec. 5 |

**Final report:** December 7, 2026.

## Data Strategy

We plan to investigate three dataset representations:

1. **Orbital-only:** Satellite orbital characteristics without environmental features.
2. **Existing fused:** Records from `canonical_fused_ml_entry`.
3. **Time-aligned fusion:** Orbital and space-weather features aligned using an explicitly defined
   sampling strategy.

The goal is to determine which representations are appropriate for each ML task, rather than
assuming the existing fused dataset is optimal.

See [Data Strategy](docs/data-strategy.md) for details.

## Development Environment

Planned infrastructure:

- **Compute:** AMD Ryzen AI Max+ 395, 128 GB RAM, Radeon 8060S
- **Platform:** Ubuntu Server, Docker Compose
- **Development:** Python, JupyterLab
- **Data:** MariaDB, with local extracts for training
- **Libraries:** scikit-learn, XGBoost, PyTorch

Initial development will use read-only access to the existing database and smaller local datasets. A
full database migration will be considered if necessary.

## Project Planning

- [Research Plan](docs/research-plan.md) — Research objectives, experimental methodology, and
  proposed project scope.
- [Implementation Plan](docs/implementation-plan.md) — Infrastructure, dataset interfaces,
  development responsibilities, and milestones.

Both documents are working plans subject to team review and revision.

## Status

**Planning and dataset evaluation.**

Next steps:

- [ ] Set up the Docker Compose/JupyterLab environment.
- [ ] Inspect database structure and data distributions.
- [ ] Evaluate the existing fusion and sampling methodology.
- [ ] Establish a reproducible preprocessing pipeline.
- [ ] Begin clustering experiments.

## Related Project

[WrightStateSatResearch](https://github.com/Chaos4082/WrightStateSatResearch) — Source data
collection, normalization, and fusion infrastructure.
