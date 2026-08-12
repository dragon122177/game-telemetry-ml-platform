from __future__ import annotations

import hashlib
import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from astra_arena.config import Settings
from astra_arena.security import hash_password
from astra_arena.services.features import rebuild_player_features
from astra_arena.services.models import train_models
from astra_arena.tables import GameSession, ModelVersion, Player, TelemetryEvent, User, new_id


async def ensure_demo_data(session: AsyncSession, settings: Settings) -> bool:
    count = int((await session.scalar(select(func.count()).select_from(User))) or 0)
    created = count == 0
    if created:
        await _seed_entities(session)
        await rebuild_player_features(session)
    model_count = int((await session.scalar(select(func.count()).select_from(ModelVersion))) or 0)
    if model_count == 0:
        await train_models(session, settings.model_directory, "ALL")
    return created


async def _seed_entities(session: AsyncSession) -> None:
    digest = hash_password("AstraArena!2026")
    session.add_all(
        [
            User(
                email="admin@astra-arena.local",
                display_name="Mika Sato",
                password_hash=digest,
                role="ADMIN",
            ),
            User(
                email="ml@astra-arena.local",
                display_name="Ren Ito",
                password_hash=digest,
                role="ML_ENGINEER",
            ),
            User(
                email="analyst@astra-arena.local",
                display_name="Aiko Mori",
                password_hash=digest,
                role="ANALYST",
            ),
        ]
    )
    rng, now = random.Random(20260811), datetime.now(UTC)
    regions, platforms, modes = (
        ["JP", "NA", "EU", "SEA", "LATAM"],
        ["PC", "PLAYSTATION", "XBOX"],
        ["RANKED", "CASUAL", "COOP"],
    )
    events: list[TelemetryEvent] = []
    for index in range(1, 97):
        dormant, unusual = index % 5 == 0 or index % 13 == 0, index % 17 == 0
        inactivity = rng.randint(14, 27) if dormant else rng.randint(0, 5)
        player = Player(
            id=new_id(),
            external_id=f"ASTRA-{index:04d}",
            region=regions[index % 5],
            platform=platforms[index % 3],
            segment="VIP" if index % 11 == 0 else "STANDARD",
            lifetime_value=Decimal(str(round(rng.uniform(20, 900), 2))),
            churned=dormant and rng.random() > 0.18,
            created_at=now - timedelta(days=rng.randint(45, 520)),
            last_seen_at=now - timedelta(days=inactivity),
        )
        session.add(player)
        for session_index in range(rng.randint(3, 6) if dormant else rng.randint(8, 17)):
            started = player.last_seen_at - timedelta(
                days=rng.randint(0, 22), hours=rng.randint(0, 20)
            )
            duration = rng.randint(420, 4200)
            session_id = str(uuid5(NAMESPACE_URL, f"astra-arena/session/{index}/{session_index}"))
            game_session = GameSession(
                id=session_id,
                player_id=player.id,
                started_at=started,
                ended_at=started + timedelta(seconds=duration),
                duration_seconds=duration,
                mode=rng.choice(modes),
                result="WIN" if rng.random() < (0.31 if dormant else 0.48) else "LOSS",
                actions_count=int(rng.uniform(18, 60) * (3.1 if unusual else 1) * duration / 60),
                purchases_count=1 if rng.random() < (0.03 if dormant else 0.18) else 0,
                latency_p95_ms=rng.uniform(28, 125),
                headshot_ratio=min(rng.uniform(0.12, 0.48) * (1.85 if unusual else 1), 0.99),
                economy_delta=rng.gauss(80, 95) * (4.5 if unusual else 1),
            )
            session.add(game_session)
            signature = f"{player.external_id}:{session_id}:{session_index}"
            events.append(
                TelemetryEvent(
                    player_id=player.id,
                    session_id=session_id,
                    event_type="session.summary",
                    sequence=0,
                    happened_at=started,
                    payload={"synthetic": True},
                    checksum=hashlib.sha256(signature.encode()).hexdigest(),
                )
            )
    # Flush parent rows first so foreign-key enforcement is portable across engines.
    await session.flush()
    session.add_all(events)
    await session.flush()
