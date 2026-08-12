from __future__ import annotations

import hashlib
import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from astra_arena.schemas import IngestionResult, TelemetryBatchInput
from astra_arena.tables import GameSession, IngestionBatch, PipelineJob, Player, TelemetryEvent


async def ingest_batch(session: AsyncSession, payload: TelemetryBatchInput) -> IngestionResult:
    existing = await session.scalar(
        select(IngestionBatch).where(IngestionBatch.idempotency_key == payload.idempotency_key)
    )
    if existing is not None:
        return IngestionResult(
            batch_id=existing.id,
            accepted=existing.accepted_count,
            duplicates=existing.duplicate_count,
            replayed=True,
        )
    accepted = duplicates = 0
    for item in payload.events:
        player = await session.scalar(
            select(Player).where(Player.external_id == item.external_player_id)
        )
        game_session = await session.get(GameSession, item.session_id)
        if player is None or game_session is None or game_session.player_id != player.id:
            raise ValueError(
                f"unknown player/session pair: {item.external_player_id}/{item.session_id}"
            )
        canonical = item.model_dump(mode="json")
        checksum = hashlib.sha256(
            json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        duplicate = await session.scalar(
            select(TelemetryEvent.id).where(TelemetryEvent.checksum == checksum)
        )
        if duplicate:
            duplicates += 1
            continue
        sequence_checksum = await session.scalar(
            select(TelemetryEvent.checksum).where(
                TelemetryEvent.session_id == item.session_id,
                TelemetryEvent.sequence == item.sequence,
            )
        )
        if sequence_checksum is not None:
            raise ValueError(f"sequence conflict for session {item.session_id}: {item.sequence}")
        session.add(
            TelemetryEvent(
                player_id=player.id,
                session_id=game_session.id,
                event_type=item.event_type,
                sequence=item.sequence,
                happened_at=item.happened_at,
                numeric_value=item.numeric_value,
                payload=item.payload,
                checksum=checksum,
            )
        )
        accepted += 1
    batch = IngestionBatch(
        idempotency_key=payload.idempotency_key,
        source=payload.source,
        event_count=len(payload.events),
        accepted_count=accepted,
        duplicate_count=duplicates,
    )
    session.add(batch)
    session.add(PipelineJob(kind="REFRESH_FEATURES", priority=50, payload={"batch_id": batch.id}))
    await session.flush()
    return IngestionResult(
        batch_id=batch.id, accepted=accepted, duplicates=duplicates, replayed=False
    )
