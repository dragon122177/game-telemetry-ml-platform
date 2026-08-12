from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from astra_arena.native import window_stats
from astra_arena.tables import GameSession

FEATURE_NAMES = [
    "sessions_30d",
    "avg_session_minutes",
    "win_rate",
    "actions_per_minute",
    "latency_p95_ms",
    "purchase_rate",
    "days_since_active",
    "headshot_ratio",
    "economy_volatility",
]


@dataclass(frozen=True, slots=True)
class FeatureRecord:
    sessions_30d: float
    avg_session_minutes: float
    win_rate: float
    actions_per_minute: float
    latency_p95_ms: float
    purchase_rate: float
    days_since_active: float
    headshot_ratio: float
    economy_volatility: float

    def vector(self) -> list[float]:
        return [
            self.sessions_30d,
            self.avg_session_minutes,
            self.win_rate,
            self.actions_per_minute,
            self.latency_p95_ms,
            self.purchase_rate,
            self.days_since_active,
            self.headshot_ratio,
            self.economy_volatility,
        ]


def aggregate_sessions(
    sessions: list[GameSession], *, now: datetime | None = None
) -> FeatureRecord:
    if not sessions:
        raise ValueError("at least one session is required")
    reference = now or datetime.now(UTC)
    durations = [item.duration_seconds / 60 for item in sessions]
    action_rates = [item.actions_count / max(item.duration_seconds / 60, 1) for item in sessions]
    duration_stats = window_stats(durations)
    action_stats = window_stats(action_rates)
    latency_stats = window_stats(item.latency_p95_ms for item in sessions)
    headshot_stats = window_stats(item.headshot_ratio for item in sessions)
    economy_stats = window_stats(item.economy_delta for item in sessions)
    most_recent = max(item.ended_at for item in sessions)
    if most_recent.tzinfo is None:
        most_recent = most_recent.replace(tzinfo=UTC)
    return FeatureRecord(
        sessions_30d=float(len(sessions)),
        avg_session_minutes=duration_stats.mean,
        win_rate=sum(item.result == "WIN" for item in sessions) / len(sessions),
        actions_per_minute=action_stats.mean,
        latency_p95_ms=latency_stats.maximum,
        purchase_rate=sum(item.purchases_count for item in sessions) / len(sessions),
        days_since_active=max((reference - most_recent).total_seconds() / 86_400, 0),
        headshot_ratio=headshot_stats.mean,
        economy_volatility=economy_stats.variance**0.5,
    )
