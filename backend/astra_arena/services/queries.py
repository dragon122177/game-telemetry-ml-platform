from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from astra_arena.schemas import AlertView, ModelView, OverviewResponse, PlayerSummary
from astra_arena.tables import Alert, GameSession, ModelVersion, Player, Prediction, TelemetryEvent


async def latest_scores(
    session: AsyncSession, player_ids: list[str]
) -> dict[str, dict[str, float]]:
    if not player_ids:
        return {}
    rows = (
        await session.execute(
            select(Prediction, ModelVersion)
            .join(ModelVersion, ModelVersion.id == Prediction.model_version_id)
            .where(Prediction.player_id.in_(player_ids), ModelVersion.status == "ACTIVE")
            .order_by(Prediction.created_at.desc())
        )
    ).all()
    result: dict[str, dict[str, float]] = {}
    for prediction, model in rows:
        result.setdefault(prediction.player_id, {}).setdefault(model.model_type, prediction.score)
    return result


async def list_players(session: AsyncSession, search: str | None = None) -> list[PlayerSummary]:
    statement = select(Player).order_by(Player.last_seen_at.desc()).limit(100)
    if search:
        statement = statement.where(Player.external_id.ilike(f"%{search}%"))
    players = list((await session.scalars(statement)).all())
    scores = await latest_scores(session, [item.id for item in players])
    return [
        PlayerSummary(
            id=item.id,
            external_id=item.external_id,
            region=item.region,
            platform=item.platform,
            segment=item.segment,
            lifetime_value=float(item.lifetime_value),
            churned=item.churned,
            last_seen_at=item.last_seen_at,
            churn_risk=scores.get(item.id, {}).get("CHURN"),
            anomaly_score=scores.get(item.id, {}).get("ANOMALY"),
        )
        for item in players
    ]


async def overview(session: AsyncSession) -> OverviewResponse:
    now = datetime.now(UTC)
    day_ago, week_ago = now - timedelta(days=1), now - timedelta(days=7)
    queries = [
        select(func.count()).select_from(Player),
        select(func.count()).select_from(Player).where(Player.last_seen_at >= week_ago),
        select(func.count()).select_from(GameSession).where(GameSession.started_at >= day_ago),
        select(func.count())
        .select_from(TelemetryEvent)
        .where(TelemetryEvent.happened_at >= day_ago),
        select(func.count()).select_from(Alert).where(Alert.status == "OPEN"),
        select(func.count()).select_from(ModelVersion).where(ModelVersion.status == "ACTIVE"),
        select(func.count()).select_from(Prediction).where(Prediction.label == "HIGH_RISK"),
    ]
    counts = [int((await session.scalar(query)) or 0) for query in queries]
    regions = (
        await session.execute(select(Player.region, func.count(Player.id)).group_by(Player.region))
    ).all()
    models = list(
        (await session.scalars(select(ModelVersion).where(ModelVersion.status == "ACTIVE"))).all()
    )
    alerts = list(
        (await session.scalars(select(Alert).order_by(Alert.created_at.desc()).limit(5))).all()
    )
    return OverviewResponse(
        players=counts[0],
        active_players=counts[1],
        sessions_24h=counts[2],
        events_24h=counts[3],
        open_alerts=counts[4],
        active_models=counts[5],
        high_risk_players=counts[6],
        regions=[{"region": region, "players": count} for region, count in regions],
        model_health=[
            {
                "model_type": item.model_type,
                "version": item.version,
                "algorithm": item.algorithm,
                "metrics": item.metrics,
                "status": item.status,
            }
            for item in models
        ],
        recent_alerts=[AlertView.model_validate(item) for item in alerts],
    )


async def list_models(session: AsyncSession) -> list[ModelView]:
    models = (
        await session.scalars(select(ModelVersion).order_by(ModelVersion.trained_at.desc()))
    ).all()
    return [ModelView.model_validate(item) for item in models]


async def list_alerts(session: AsyncSession) -> list[AlertView]:
    alerts = (
        await session.scalars(select(Alert).order_by(Alert.created_at.desc()).limit(100))
    ).all()
    return [AlertView.model_validate(item) for item in alerts]
