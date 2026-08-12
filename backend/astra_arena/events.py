from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any, cast
from uuid import uuid4

from redis.asyncio import Redis


@dataclass(frozen=True, slots=True)
class DomainEvent:
    id: str
    type: str
    occurred_at: str
    payload: dict[str, Any]


class EventBus:
    """Real-time fan-out backed by Redis when configured, with a local test mode."""

    channel = "astra-arena:domain-events"

    def __init__(self, redis_url: str | None = None) -> None:
        self._subscribers: set[asyncio.Queue[DomainEvent]] = set()
        self._lock = asyncio.Lock()
        self._redis: Redis | None = (
            Redis.from_url(redis_url, decode_responses=True) if redis_url else None
        )

    @property
    def distributed(self) -> bool:
        return self._redis is not None

    async def ready(self) -> bool:
        return self._redis is None or bool(await self._redis.ping())

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()

    async def publish(self, event_type: str, payload: dict[str, Any]) -> DomainEvent:
        event = DomainEvent(str(uuid4()), event_type, datetime.now(UTC).isoformat(), payload)
        if self._redis is not None:
            await self._redis.publish(
                self.channel, json.dumps(asdict(event), separators=(",", ":"))
            )
            return event
        await self._publish_local(event)
        return event

    async def _publish_local(self, event: DomainEvent) -> None:
        async with self._lock:
            subscribers = tuple(self._subscribers)
        for queue in subscribers:
            if queue.full():
                _ = queue.get_nowait()
            queue.put_nowait(event)

    async def subscribe(self) -> AsyncIterator[DomainEvent]:
        if self._redis is not None:
            async for event in self._subscribe_redis():
                yield event
            return
        async for event in self._subscribe_local():
            yield event

    async def _subscribe_local(self) -> AsyncIterator[DomainEvent]:
        queue: asyncio.Queue[DomainEvent] = asyncio.Queue(maxsize=100)
        async with self._lock:
            self._subscribers.add(queue)
        try:
            while True:
                yield await queue.get()
        finally:
            async with self._lock:
                self._subscribers.discard(queue)

    async def _subscribe_redis(self) -> AsyncIterator[DomainEvent]:
        assert self._redis is not None
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(self.channel)
        try:
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                body = cast(dict[str, Any], json.loads(str(message["data"])))
                yield DomainEvent(
                    id=str(body["id"]),
                    type=str(body["type"]),
                    occurred_at=str(body["occurred_at"]),
                    payload=cast(dict[str, Any], body["payload"]),
                )
        finally:
            await pubsub.unsubscribe(self.channel)
            await cast(Any, pubsub).aclose()
