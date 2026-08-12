from __future__ import annotations

import numpy as np


def population_stability_index(
    baseline: list[float], current: list[float], bins: int = 10
) -> float:
    if len(baseline) < bins or len(current) < bins:
        raise ValueError("both populations must contain at least one row per bin")
    expected, observed = (
        np.asarray(baseline, dtype=np.float64),
        np.asarray(current, dtype=np.float64),
    )
    if not np.isfinite(expected).all() or not np.isfinite(observed).all():
        raise ValueError("populations must contain finite values")
    boundaries = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1)))
    if len(boundaries) < 3:
        return 0.0
    boundaries[0], boundaries[-1] = -np.inf, np.inf
    expected_counts, _ = np.histogram(expected, bins=boundaries)
    observed_counts, _ = np.histogram(observed, bins=boundaries)
    expected_ratio = np.clip(expected_counts / len(expected), 1e-6, None)
    observed_ratio = np.clip(observed_counts / len(observed), 1e-6, None)
    return round(
        float(np.sum((observed_ratio - expected_ratio) * np.log(observed_ratio / expected_ratio))),
        6,
    )


def drift_level(psi: float) -> str:
    return "STABLE" if psi < 0.1 else "WATCH" if psi < 0.25 else "DRIFTED"
