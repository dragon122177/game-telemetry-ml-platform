from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from astra_arena.ml.features import aggregate_sessions
from astra_arena.tables import Player, PlayerFeature


async def rebuild_player_features(session: AsyncSession) -> int:
    now, cutoff = datetime.now(UTC), datetime.now(UTC) - timedelta(days=30)
    players = (await session.scalars(select(Player).options(selectinload(Player.sessions)))).all()
    updated = 0
    for player in players:
        recent = [item for item in player.sessions if _utc(item.ended_at) >= cutoff]
        if not recent:
            continue
        values = aggregate_sessions(recent, now=now)
        feature = await session.get(PlayerFeature, player.id)
        if feature is None:
            feature = PlayerFeature(player_id=player.id, generated_at=now)
            session.add(feature)
        feature.generated_at = now
        feature.sessions_30d = int(values.sessions_30d)
        feature.avg_session_minutes = values.avg_session_minutes
        feature.win_rate = values.win_rate
        feature.actions_per_minute = values.actions_per_minute
        feature.latency_p95_ms = values.latency_p95_ms
        feature.purchase_rate = values.purchase_rate
        feature.days_since_active = values.days_since_active
        feature.headshot_ratio = values.headshot_ratio
        feature.economy_volatility = values.economy_volatility
        feature.feature_version = "gameplay-v1"
        updated += 1
    await session.flush()
    return updated


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)
