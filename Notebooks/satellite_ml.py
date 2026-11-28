"""Shared conventions for the SatelliteML forecasting and clustering notebooks."""

from hashlib import file_digest
from pathlib import Path

import numpy as np

ORBITAL = ["mean_motion_rev_day", "eccentricity", "inclination_deg", "bstar"]
WEATHER = [
    "bt_nt",
    "bz_gsm_nt",
    "proton_density_cm3",
    "solar_wind_speed_kms",
    "kp",
    "dst_nt",
    "ap",
    "f107_sfu",
]
TARGET = "delta_mean_motion"


def sha256_file(path):
    """Fingerprint the file bytes without loading the whole Parquet file into RAM."""
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def xgb_params(rounds=1500, patience=25):
    """Return a fresh parameter dictionary for a controlled model comparison."""
    return {
        "objective": "reg:squarederror",
        "tree_method": "hist",
        "n_estimators": rounds,
        "max_depth": 4,
        "learning_rate": 0.05,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "eval_metric": "mae",
        "early_stopping_rounds": patience,
        "random_state": 42,
        "n_jobs": 8,
    }


def fit_xgb(x_train, y_train, x_valid, y_valid, params):
    """Fit on training rows. Only validation MAE controls early stopping."""
    from xgboost import XGBRegressor

    model = XGBRegressor(**params)
    model.fit(x_train, y_train, eval_set=[(x_valid, y_valid)], verbose=100)
    return model


def fit_columns(train, valid, columns, params):
    """Use the same ordered predictors on both chronological partitions."""
    return fit_xgb(train[columns], train[TARGET], valid[columns], valid[TARGET], params)


def error_metrics(actual, predicted):
    """Summarize one model on one set of forecast pairs, preserving input precision."""
    from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

    actual, predicted = np.asarray(actual), np.asarray(predicted)
    if actual.ndim != 1 or predicted.shape != actual.shape or not actual.size:
        raise ValueError("Expected equally sized, nonempty vectors of forecast pairs")
    residual = predicted - actual
    error = np.abs(residual)
    median, p90, p99 = np.quantile(error, [0.50, 0.90, 0.99])
    return {
        "Samples": len(actual),
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": root_mean_squared_error(actual, predicted),
        "R2": r2_score(actual, predicted),
        "Median_Error": median,
        "P90_Error": p90,
        "P99_Error": p99,
        "Max_Error": error.max(),
        "Mean_Signed_Error": residual.mean(),
        "Std_Abs_Error": error.std(),
    }


def evaluate_splits(splits, models, columns):
    """Score persistence and each fitted model against exactly the same rows."""
    import pandas as pd

    rows = []
    for split, frame in splits:
        actual = frame[TARGET].to_numpy()
        rows.append(
            dict(
                Dataset=split,
                Model="Persistence",
                **error_metrics(actual, np.zeros_like(actual)),
            )
        )
        for name, model in models.items():
            rows.append(
                dict(
                    Dataset=split,
                    Model=name,
                    **error_metrics(actual, model.predict(frame[columns])),
                )
            )
    return pd.DataFrame(rows)


def check_memberships(rows, *, rtol: float = 0.0) -> None:
    """Check assigned states only. Each row distributes unit mass across clusters."""
    values = np.asarray(rows)
    assert values.ndim == 2 and values.shape[1] >= 2
    assert np.isfinite(values).all() and ((0 <= values) & (values <= 1)).all()
    np.testing.assert_allclose(values.sum(axis=1), 1.0, atol=1e-10, rtol=rtol)


def fuzzy_scores(centers, memberships, distances, m, fpc):
    """Summarize fuzzy partitions using scikit-fuzzy's cluster-by-state layout."""
    from scipy.spatial.distance import pdist

    k, n_states = memberships.shape
    check_memberships(memberships.T, rtol=1e-7)
    objective = np.sum(memberships**m * distances**2)
    separation = pdist(centers, metric="sqeuclidean").min()
    # Coincident centers make the Xie–Beni denominator unusable.
    xb = objective / (n_states * separation) if separation > 1e-12 else np.inf
    log_u = np.log(np.clip(memberships, 1e-12, 1.0))
    counts = np.bincount(memberships.argmax(axis=0), minlength=k)
    return {
        "FPC": fpc,
        "Modified_FPC": (k * fpc - 1) / (k - 1),
        "Partition_Entropy": -np.sum(memberships * log_u) / n_states,
        "Xie_Beni": xb,
        "Smallest_dominant_cluster_n": int(counts.min()),
    }


def count_value(row: tuple | None) -> int:
    """Read the single integer returned by a COUNT(*) query."""
    if row is None or len(row) != 1 or not isinstance(row[0], int):
        raise ValueError(f"Expected one integer count, received {row!r}")
    return row[0]
