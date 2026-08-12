from datetime import UTC, datetime
from pathlib import Path

import pytest
from astra_arena.database import Database
from astra_arena.events import EventBus
from astra_arena.services.jobs import claim_job, complete_job, fail_job
from astra_arena.tables import PipelineJob


@pytest.mark.asyncio
async def test_job_state_transitions(tmp_path: Path) -> None:
    database = Database(f"sqlite+aiosqlite:///{tmp_path}/jobs.db")
    await database.initialize()
    async with database.session() as session:
        assert await claim_job(session) is None
        job = PipelineJob(kind="REFRESH_FEATURES", available_at=datetime.now(UTC), max_attempts=2)
        session.add(job)
        await session.flush()
        claimed = await claim_job(session)
        assert claimed is job and job.status == "RUNNING"
        fail_job(job, RuntimeError("temporary"))
        assert job.status == "RETRY_WAIT"
        job.attempts = 2
        fail_job(job, RuntimeError("permanent"))
        assert job.status == "FAILED"
        complete_job(job)
        assert job.status == "SUCCEEDED"
    await database.close()


@pytest.mark.asyncio
async def test_event_bus_delivers() -> None:
    bus, stream = EventBus(), EventBus().subscribe()
    await stream.aclose()
    stream = bus.subscribe()
    import asyncio

    pending = asyncio.create_task(anext(stream))
    await asyncio.sleep(0)
    event = await bus.publish("batch.completed", {"accepted": 4})
    assert await pending == event
    await stream.aclose()
