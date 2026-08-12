from __future__ import annotations

import asyncio
import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import joblib
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from astra_arena.ml.features import FEATURE_NAMES
from astra_arena.ml.training import (
    anomaly_score,
    churn_probability,
    explain_churn,
    train_anomaly_model,
    train_churn_model,
)
from astra_arena.tables import Alert, ModelVersion, Player, PlayerFeature, Prediction, TrainingRun


def feature_vector(feature: PlayerFeature) -> list[float]:
    return [
        float(feature.sessions_30d),
        feature.avg_session_minutes,
        feature.win_rate,
        feature.actions_per_minute,
        feature.latency_p95_ms,
        feature.purchase_rate,
        feature.days_since_active,
        feature.headshot_ratio,
        feature.economy_volatility,
    ]


async def train_models(
    session: AsyncSession, model_directory: Path, requested_type: str = "ALL"
) -> list[str]:
    pairs = list((await session.execute(select(PlayerFeature, Player).join(Player))).all())
    rows = [feature_vector(feature) for feature, _ in pairs]
    labels = [int(player.churned) for _, player in pairs]
    if not rows:
        raise ValueError("no feature rows are available for training")
    requested = ["CHURN", "ANOMALY"] if requested_type == "ALL" else [requested_type]
    model_directory.mkdir(parents=True, exist_ok=True)
    model_ids: list[str] = []
    for model_type in requested:
        run = TrainingRun(model_type=model_type, status="RUNNING", training_rows=len(rows))
        session.add(run)
        await session.flush()
        try:
            if model_type == "CHURN":
                artifact = await asyncio.to_thread(train_churn_model, rows, labels)
            else:
                artifact = await asyncio.to_thread(train_anomaly_model, rows)
            version = f"{datetime.now(UTC):%Y.%m.%d}.{str(uuid4())[:8]}"
            path = model_directory / f"{model_type.lower()}-{version}.joblib"
            await asyncio.to_thread(joblib.dump, artifact.model, path)
            await session.execute(
                update(ModelVersion)
                .where(ModelVersion.model_type == model_type, ModelVersion.status == "ACTIVE")
                .values(status="RETIRED")
            )
            model = ModelVersion(
                training_run_id=run.id,
                model_type=model_type,
                version=version,
                algorithm=artifact.algorithm,
                artifact_path=str(path),
                checksum=hashlib.sha256(path.read_bytes()).hexdigest(),
                metrics=artifact.metrics,
                feature_schema=FEATURE_NAMES,
                status="ACTIVE",
                training_rows=len(rows),
            )
            session.add(model)
            await session.flush()
            await generate_predictions(session, model, artifact.model, pairs)
            run.status, run.completed_at, run.metrics = (
                "SUCCEEDED",
                datetime.now(UTC),
                artifact.metrics,
            )
            model_ids.append(model.id)
        except Exception as exc:
            run.status, run.completed_at, run.error = "FAILED", datetime.now(UTC), str(exc)
            raise
    await session.flush()
    return model_ids


async def generate_predictions(
    session: AsyncSession, model: ModelVersion, artifact: Any, pairs: list[Any]
) -> None:
    for feature, player in pairs:
        row = feature_vector(feature)
        if model.model_type == "CHURN":
            score = churn_probability(artifact, row)
            label = "HIGH_RISK" if score >= 0.7 else "WATCH" if score >= 0.45 else "HEALTHY"
            explanation: dict[str, Any] = {"drivers": explain_churn(artifact, row)}
        else:
            score = anomaly_score(artifact, row)
            threshold = float(model.metrics["alert_threshold"])
            label = "ANOMALOUS" if score >= threshold else "NORMAL"
            explanation = {"threshold": threshold, "observed_score": round(score, 4)}
        session.add(
            Prediction(
                player_id=player.id,
                model_version_id=model.id,
                score=score,
                label=label,
                explanation=explanation,
            )
        )
        if model.model_type == "ANOMALY" and label == "ANOMALOUS":
            session.add(
                Alert(
                    player_id=player.id,
                    category="GAMEPLAY_ANOMALY",
                    severity="HIGH",
                    title=f"Unusual telemetry pattern for {player.external_id}",
                    details=explanation,
                )
            )
