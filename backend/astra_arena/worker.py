from __future__ import annotations

import asyncio
import logging

from astra_arena.config import get_settings
from astra_arena.database import Database
from astra_arena.services.features import rebuild_player_features
from astra_arena.services.jobs import claim_job, complete_job, fail_job

logger = logging.getLogger("astra.worker")


async def run_worker() -> None:
    settings = get_settings()
    database = Database(settings.database_url)
    await database.initialize()
    try:
        while True:
            async with database.session() as session:
                job = await claim_job(session)
                if job is None:
                    await asyncio.sleep(1)
                    continue
                try:
                    if job.kind != "REFRESH_FEATURES":
                        raise ValueError(f"unsupported job kind: {job.kind}")
                    await rebuild_player_features(session)
                    complete_job(job)
                except Exception as exc:
                    fail_job(job, exc)
                    logger.exception("pipeline job failed")
    finally:
        await database.close()


if __name__ == "__main__":
    asyncio.run(run_worker())
