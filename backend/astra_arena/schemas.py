from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=200)


class UserView(BaseModel):
    id: str
    email: str
    display_name: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserView


class TelemetryEventInput(BaseModel):
    external_player_id: str = Field(min_length=1, max_length=80)
    session_id: str = Field(min_length=1, max_length=36)
    event_type: str = Field(pattern=r"^[a-z][a-z0-9_.-]{1,47}$")
    sequence: int = Field(ge=0, le=10_000_000)
    happened_at: datetime
    numeric_value: float | None = None
    payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("numeric_value")
    @classmethod
    def finite_value(cls, value: float | None) -> float | None:
        if value is not None and not (-1e12 < value < 1e12):
            raise ValueError("numeric_value is outside the accepted range")
        return value


class TelemetryBatchInput(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=120)
    source: str = Field(min_length=2, max_length=80)
    events: list[TelemetryEventInput] = Field(min_length=1, max_length=1000)


class IngestionResult(BaseModel):
    batch_id: str
    accepted: int
    duplicates: int
    replayed: bool


class PlayerSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    external_id: str
    region: str
    platform: str
    segment: str
    lifetime_value: float
    churned: bool
    last_seen_at: datetime
    churn_risk: float | None = None
    anomaly_score: float | None = None


class ModelView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    model_type: str
    version: str
    algorithm: str
    metrics: dict[str, Any]
    feature_schema: list[str]
    status: str
    training_rows: int
    trained_at: datetime


class TrainRequest(BaseModel):
    model_type: Literal["CHURN", "ANOMALY", "ALL"] = "ALL"


class AlertView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    player_id: str | None
    category: str
    severity: str
    title: str
    details: dict[str, Any]
    status: str
    created_at: datetime
    acknowledged_at: datetime | None


class OverviewResponse(BaseModel):
    players: int
    active_players: int
    sessions_24h: int
    events_24h: int
    open_alerts: int
    active_models: int
    high_risk_players: int
    regions: list[dict[str, Any]]
    model_health: list[dict[str, Any]]
    recent_alerts: list[AlertView]
