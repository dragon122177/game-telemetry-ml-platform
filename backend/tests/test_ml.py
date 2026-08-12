import random
from datetime import UTC, datetime, timedelta

import pytest
from astra_arena.ml.features import FEATURE_NAMES, aggregate_sessions
from astra_arena.ml.monitoring import drift_level, population_stability_index
from astra_arena.ml.training import (
    anomaly_score,
    churn_probability,
    explain_churn,
    train_anomaly_model,
    train_churn_model,
)
from astra_arena.tables import GameSession


def rows() -> tuple[list[list[float]], list[int]]:
    rng, data, labels = random.Random(42), [], []
    for index in range(100):
        churned = index % 4 == 0
        data.append(
            [
                rng.uniform(2, 6) if churned else rng.uniform(10, 22),
                rng.uniform(8, 20) if churned else rng.uniform(25, 55),
                rng.uniform(0.2, 0.4) if churned else rng.uniform(0.42, 0.65),
                rng.uniform(10, 25) if churned else rng.uniform(28, 55),
                rng.uniform(90, 180),
                rng.uniform(0, 0.08) if churned else rng.uniform(0.1, 0.4),
                rng.uniform(12, 25) if churned else rng.uniform(0, 5),
                rng.uniform(0.1, 0.5),
                rng.uniform(20, 160),
            ]
        )
        labels.append(int(churned))
    return data, labels


def test_models_train_score_and_explain() -> None:
    data, labels = rows()
    churn = train_churn_model(data, labels)
    assert churn.metrics["roc_auc"] >= 0.9
    assert churn_probability(churn.model, data[0]) > churn_probability(churn.model, data[1])
    assert len(explain_churn(churn.model, data[0])) == 4
    anomaly = train_anomaly_model(data)
    assert isinstance(
        anomaly_score(anomaly.model, [80, 95, 0.99, 200, 450, 3, 0, 0.99, 1200]), float
    )


def test_model_boundaries_and_drift() -> None:
    with pytest.raises(ValueError, match="30 rows"):
        train_churn_model([[0.0] * 9] * 10, [0] * 10)
    with pytest.raises(ValueError, match="expected 9"):
        train_anomaly_model([[1.0, 2.0]] * 30)
    with pytest.raises(ValueError, match="finite"):
        population_stability_index([float("nan")] * 20, [1.0] * 20)
    assert drift_level(population_stability_index(list(range(100)), list(range(100)))) == "STABLE"
    assert drift_level(0.2) == "WATCH" and drift_level(0.3) == "DRIFTED"


def test_session_feature_aggregation() -> None:
    now = datetime.now(UTC)
    sessions = [
        GameSession(
            id="a",
            player_id="p",
            started_at=now - timedelta(minutes=20),
            ended_at=now,
            duration_seconds=1200,
            mode="RANKED",
            result="WIN",
            actions_count=600,
            purchases_count=1,
            latency_p95_ms=44,
            headshot_ratio=0.4,
            economy_delta=100,
        ),
        GameSession(
            id="b",
            player_id="p",
            started_at=now - timedelta(days=2, minutes=40),
            ended_at=now - timedelta(days=2),
            duration_seconds=2400,
            mode="RANKED",
            result="LOSS",
            actions_count=800,
            purchases_count=0,
            latency_p95_ms=88,
            headshot_ratio=0.2,
            economy_delta=-50,
        ),
    ]
    result = aggregate_sessions(sessions, now=now)
    assert len(result.vector()) == len(FEATURE_NAMES)
    assert result.avg_session_minutes == 30 and result.win_rate == 0.5
    with pytest.raises(ValueError, match="at least one"):
        aggregate_sessions([])
