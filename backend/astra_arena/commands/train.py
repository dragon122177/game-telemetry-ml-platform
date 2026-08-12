import asyncio

from astra_arena.config import get_settings
from astra_arena.database import Database
from astra_arena.services.features import rebuild_player_features
from astra_arena.services.models import train_models


async def main() -> None:
    settings = get_settings()
    database = Database(settings.database_url)
    await database.initialize()
    async with database.session() as session:
        await rebuild_player_features(session)
        await train_models(session, settings.model_directory, "ALL")
    await database.close()


if __name__ == "__main__":
    asyncio.run(main())
