import asyncio

from astra_arena.config import get_settings
from astra_arena.database import Database
from astra_arena.seed import ensure_demo_data


async def main() -> None:
    settings = get_settings()
    database = Database(settings.database_url)
    await database.initialize()
    async with database.session() as session:
        await ensure_demo_data(session, settings)
    await database.close()


if __name__ == "__main__":
    asyncio.run(main())
