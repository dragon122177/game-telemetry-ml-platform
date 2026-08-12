from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from astra_arena.tables import PipelineJob


async def claim_job(session: AsyncSession) -> PipelineJob | None:
    now = datetime.now(UTC)
    job = await session.scalar(
        select(PipelineJob)
        .where(PipelineJob.status.in_(["QUEUED", "RETRY_WAIT"]), PipelineJob.available_at <= now)
        .order_by(PipelineJob.priority, PipelineJob.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if job is None:
        return None
    job.status, job.claimed_at, job.attempts = "RUNNING", now, job.attempts + 1
    await session.flush()
    return job


def complete_job(job: PipelineJob) -> None:
    job.status, job.completed_at, job.error = "SUCCEEDED", datetime.now(UTC), None


def fail_job(job: PipelineJob, error: Exception) -> None:
    job.error = str(error)[:2000]
    if job.attempts >= job.max_attempts:
        job.status, job.completed_at = "FAILED", datetime.now(UTC)
    else:
        job.status = "RETRY_WAIT"
        job.available_at = datetime.now(UTC) + timedelta(seconds=min(2 ** max(job.attempts, 1), 60))
