from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from astra_arena.ml.features import FEATURE_NAMES


@dataclass(frozen=True, slots=True)
class TrainedArtifact:
    model: Any
    algorithm: str
    metrics: dict[str, float]
    training_rows: int


def _matrix(rows: list[list[float]]) -> np.ndarray[Any, np.dtype[np.float64]]:
    matrix = np.asarray(rows, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[1] != len(FEATURE_NAMES):
        raise ValueError(f"expected {len(FEATURE_NAMES)} features per row")
    if not np.isfinite(matrix).all():
        raise ValueError("training data contains non-finite values")
    return matrix


def train_churn_model(rows: list[list[float]], labels: list[int]) -> TrainedArtifact:
    features = _matrix(rows)
    targets = np.asarray(labels, dtype=np.int8)
    if len(features) < 30 or len(np.unique(targets)) != 2:
        raise ValueError("churn training requires at least 30 rows across both classes")
    train_x, test_x, train_y, test_y = train_test_split(
        features, targets, test_size=0.25, random_state=42, stratify=targets
    )
    model = Pipeline(
        [
            ("scale", StandardScaler()),
            (
                "classifier",
                LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42),
            ),
        ]
    )
    model.fit(train_x, train_y)
    probabilities = model.predict_proba(test_x)[:, 1]
    predictions = (probabilities >= 0.5).astype(np.int8)
    metrics = {
        "roc_auc": round(float(roc_auc_score(test_y, probabilities)), 4),
        "accuracy": round(float(accuracy_score(test_y, predictions)), 4),
        "precision": round(float(precision_score(test_y, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(test_y, predictions, zero_division=0)), 4),
        "brier_score": round(float(brier_score_loss(test_y, probabilities)), 4),
    }
    return TrainedArtifact(model, "StandardScaler + LogisticRegression", metrics, len(features))


def train_anomaly_model(rows: list[list[float]]) -> TrainedArtifact:
    features = _matrix(rows)
    if len(features) < 30:
        raise ValueError("anomaly training requires at least 30 rows")
    model = Pipeline(
        [
            ("scale", StandardScaler()),
            (
                "detector",
                IsolationForest(n_estimators=160, contamination=0.08, random_state=42, n_jobs=1),
            ),
        ]
    )
    model.fit(features)
    scores = -model.decision_function(features)
    threshold = float(np.quantile(scores, 0.92))
    metrics = {
        "score_mean": round(float(scores.mean()), 4),
        "score_std": round(float(scores.std()), 4),
        "alert_threshold": round(threshold, 4),
        "expected_alert_rate": round(float((scores >= threshold).mean()), 4),
    }
    return TrainedArtifact(model, "StandardScaler + IsolationForest", metrics, len(features))


def churn_probability(model: Any, row: list[float]) -> float:
    return float(model.predict_proba(np.asarray([row], dtype=np.float64))[0, 1])


def anomaly_score(model: Any, row: list[float]) -> float:
    return float(-model.decision_function(np.asarray([row], dtype=np.float64))[0])


def explain_churn(model: Any, row: list[float], limit: int = 4) -> list[dict[str, float | str]]:
    scaler = model.named_steps["scale"]
    classifier = model.named_steps["classifier"]
    values = scaler.transform(np.asarray([row], dtype=np.float64))[0] * classifier.coef_[0]
    ranked = sorted(
        zip(FEATURE_NAMES, values, strict=True), key=lambda item: abs(float(item[1])), reverse=True
    )[:limit]
    return [
        {
            "feature": name,
            "contribution": round(float(value), 4),
            "direction": "higher risk" if value > 0 else "lower risk",
        }
        for name, value in ranked
    ]
