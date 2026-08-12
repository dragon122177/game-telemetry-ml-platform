from __future__ import annotations

from datetime import UTC, datetime

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from astra_arena.config import Settings
from astra_arena.dependencies import get_app_settings, get_current_user, get_session, require_roles
from astra_arena.schemas import (
    AlertView,
    IngestionResult,
    LoginRequest,
    ModelView,
    OverviewResponse,
    PlayerSummary,
    TelemetryBatchInput,
    TokenResponse,
    TrainRequest,
    UserView,
)
from astra_arena.security import AuthenticatedUser, create_token, decode_token, verify_password
from astra_arena.services.features import rebuild_player_features
from astra_arena.services.models import train_models
from astra_arena.services.queries import list_alerts, list_models, list_players, overview
from astra_arena.services.telemetry import ingest_batch
from astra_arena.tables import Alert, User

router = APIRouter(prefix="/api/v1")


@router.post("/auth/login", response_model=TokenResponse, tags=["authentication"])
async def login(
    payload: LoginRequest,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> TokenResponse:
    user = await session.scalar(select(User).where(User.email == payload.email.lower()))
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    token = create_token(
        subject=user.id,
        email=user.email,
        role=user.role,
        secret=settings.token_secret,
        ttl_minutes=settings.token_ttl_minutes,
    )
    return TokenResponse(
        access_token=token,
        expires_in=settings.token_ttl_minutes * 60,
        user=UserView(id=user.id, email=user.email, display_name=user.display_name, role=user.role),
    )


@router.get("/overview", response_model=OverviewResponse, tags=["operations"])
async def get_overview(
    _user: AuthenticatedUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> OverviewResponse:
    return await overview(session)


@router.get("/players", response_model=list[PlayerSummary], tags=["players"])
async def players(
    search: str | None = Query(default=None, max_length=80),
    _user: AuthenticatedUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[PlayerSummary]:
    return await list_players(session, search)


@router.get("/models", response_model=list[ModelView], tags=["model operations"])
async def models(
    _user: AuthenticatedUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[ModelView]:
    return await list_models(session)


@router.post("/models/train", tags=["model operations"])
async def train(
    payload: TrainRequest,
    request: Request,
    _user: AuthenticatedUser = Depends(require_roles("ADMIN", "ML_ENGINEER")),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, list[str]]:
    await rebuild_player_features(session)
    ids = await train_models(session, settings.model_directory, payload.model_type)
    await session.commit()
    await request.app.state.event_bus.publish("models.training.completed", {"model_ids": ids})
    return {"model_ids": ids}


@router.post("/telemetry/batches", response_model=IngestionResult, tags=["telemetry"])
async def telemetry_batch(
    payload: TelemetryBatchInput,
    request: Request,
    _user: AuthenticatedUser = Depends(require_roles("ADMIN", "ML_ENGINEER")),
    session: AsyncSession = Depends(get_session),
) -> IngestionResult:
    try:
        result = await ingest_batch(session, payload)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    await session.commit()
    await request.app.state.event_bus.publish("telemetry.batch.completed", result.model_dump())
    return result


@router.get("/alerts", response_model=list[AlertView], tags=["alerts"])
async def alerts(
    _user: AuthenticatedUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[AlertView]:
    return await list_alerts(session)


@router.post("/alerts/{alert_id}/acknowledge", response_model=AlertView, tags=["alerts"])
async def acknowledge(
    alert_id: str,
    _user: AuthenticatedUser = Depends(require_roles("ADMIN", "ML_ENGINEER")),
    session: AsyncSession = Depends(get_session),
) -> AlertView:
    alert = await session.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    if alert.status == "OPEN":
        alert.status, alert.acknowledged_at = "ACKNOWLEDGED", datetime.now(UTC)
    await session.flush()
    return AlertView.model_validate(alert)


@router.websocket("/live")
async def live(websocket: WebSocket, token: str) -> None:
    try:
        payload = decode_token(token, websocket.app.state.settings.token_secret)
    except ValueError:
        await websocket.close(code=4401)
        return
    await websocket.accept()
    await websocket.send_json(
        {"type": "connected", "payload": {"email": payload["email"], "role": payload["role"]}}
    )
    try:
        async for event in websocket.app.state.event_bus.subscribe():
            await websocket.send_json(
                {
                    "id": event.id,
                    "type": event.type,
                    "occurred_at": event.occurred_at,
                    "payload": event.payload,
                }
            )
    except WebSocketDisconnect:
        return
