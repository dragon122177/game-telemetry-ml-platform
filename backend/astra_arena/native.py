from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

try:
    import astra_native as _native
except ImportError:  # pragma: no cover
    _native = None


@dataclass(frozen=True, slots=True)
class WindowStats:
    count: int
    mean: float
    variance: float
    minimum: float
    maximum: float


def _python_stats(values: list[float]) -> WindowStats:
    if not values:
        raise ValueError("values must not be empty")
    mean = m2 = 0.0
    minimum, maximum = math.inf, -math.inf
    for count, value in enumerate(values, start=1):
        if not math.isfinite(value):
            raise ValueError("values must be finite")
        delta = value - mean
        mean += delta / count
        m2 += delta * (value - mean)
        minimum, maximum = min(minimum, value), max(maximum, value)
    variance = m2 / (len(values) - 1) if len(values) > 1 else 0.0
    return WindowStats(len(values), mean, variance, minimum, maximum)


def window_stats(values: Iterable[float]) -> WindowStats:
    materialized = [float(value) for value in values]
    if _native is None:
        return _python_stats(materialized)
    result = _native.window_stats(materialized)
    return WindowStats(
        int(result["count"]),
        float(result["mean"]),
        float(result["variance"]),
        float(result["min"]),
        float(result["max"]),
    )


def feature_hash(value: str) -> int:
    if _native is not None:
        return int(_native.feature_hash(value))
    result = 14695981039346656037
    for byte in value.encode():
        result ^= byte
        result = (result * 1099511628211) & ((1 << 64) - 1)
    return result


def native_acceleration_enabled() -> bool:
    return _native is not None
